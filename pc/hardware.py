"""Lee el hardware del PC.

Fuente principal: el servidor web de LibreHardwareMonitor (data.json).
Si LHM no está abierto, usa un plan B: CPU y RAM con la API de Windows
y la GPU con nvidia-smi (sin temperaturas de CPU ni ventiladores).
"""
import json
import logging
import re
import subprocess
import sys
import threading
import time
import urllib.request

log = logging.getLogger("panel.hardware")
ES_WINDOWS = sys.platform == "win32"
SIN_VENTANA = 0x08000000 if ES_WINDOWS else 0

_NUM = re.compile(r"-?\d[\d.,]*")
_COMA_DECIMAL = re.compile(r"\d,\d(?!\d)")


def _numero(texto, coma_decimal=False):
    """Convierte '61,4 °C', '1.034 RPM' o '61.4 °C' en número.
    LHM usa el formato regional de Windows: en español la coma es decimal
    y el punto separa miles."""
    if texto is None:
        return None
    if isinstance(texto, (int, float)):
        return float(texto)
    m = _NUM.search(str(texto))
    if not m:
        return None
    n = m.group(0).rstrip(".,")
    n = n.replace(".", "").replace(",", ".") if coma_decimal else n.replace(",", "")
    try:
        return float(n)
    except ValueError:
        return None


def _usa_coma_decimal(nodo):
    if _COMA_DECIMAL.search(str(nodo.get("Value") or "")):
        return True
    return any(_usa_coma_decimal(h) for h in nodo.get("Children") or [])


# ---------------------------------------------------------------- LHM

TIPOS_GRUPO = {"temperatures": "Temperature", "load": "Load", "fans": "Fan",
               "data": "Data", "smalldata": "SmallData", "clocks": "Clock",
               "powers": "Power", "controls": "Control", "voltages": "Voltage"}


def _hoja_sensores(nodo, hardware=None, grupo=None, salida=None, coma=False):
    """Aplana el árbol de LHM en una lista de sensores."""
    if salida is None:
        salida = []
        coma = _usa_coma_decimal(nodo)
    img = (nodo.get("ImageURL") or "").lower()
    hijos = nodo.get("Children") or []
    if any(k in img for k in ("cpu.png", "nvidia.png", "ati.png", "intel.png", "ram.png",
                               "mainboard.png", "chip.png", "hdd.png", "nic.png", "gpu")):
        hardware = {"nombre": nodo.get("Text", ""), "img": img}
    if hijos:
        texto = (nodo.get("Text") or "").lower().replace(" ", "")
        nuevo_grupo = TIPOS_GRUPO.get(texto, grupo)
        for h in hijos:
            _hoja_sensores(h, hardware, nuevo_grupo, salida, coma)
    elif hardware is not None and nodo.get("Value") not in (None, ""):
        salida.append({
            "hw": hardware["nombre"], "img": hardware["img"],
            "id": (nodo.get("SensorId") or "").lower(),
            "tipo": nodo.get("Type") or grupo or "",
            "nombre": nodo.get("Text", ""),
            "valor": _numero(nodo.get("Value"), coma),
        })
    return salida


def _es_cpu(s):
    return "cpu.png" in s["img"] or "cpu/" in s["id"]


def _es_gpu(s):
    # Solo la NVIDIA (evita confundirla con la gráfica integrada)
    return "nvidia" in s["img"] or "gpu-nvidia" in s["id"]


def _es_ram(s):
    # LHM muestra también la "memoria virtual" (RAM + archivo de paginación) con el
    # mismo icono y los mismos nombres de sensor: hay que descartarla.
    if "virtual" in s["hw"].lower() or "virtual" in s["nombre"].lower() or "/vram" in s["id"]:
        return False
    return "ram.png" in s["img"] or s["id"].startswith("/ram")


def _buscar(sensores, filtro, tipo, nombres):
    """Primer sensor que coincida (por orden de preferencia de nombre)."""
    cand = [s for s in sensores if filtro(s) and s["tipo"] == tipo and s["valor"] is not None]
    for n in nombres:
        for s in cand:
            if s["nombre"].lower() == n.lower():
                return s["valor"]
    for n in nombres:
        for s in cand:
            if n.lower() in s["nombre"].lower():
                return s["valor"]
    return None


def resumir_lhm(arbol):
    s = _hoja_sensores(arbol)
    cpu_nombre = next((x["hw"] for x in s if _es_cpu(x)), "CPU")
    gpu_nombre = next((x["hw"] for x in s if _es_gpu(x)), "GPU")

    cpu_temp = _buscar(s, _es_cpu, "Temperature",
                       ["Core (Tctl/Tdie)", "CPU Package", "Package", "Core Average", "Core Max", "Tctl"])
    if cpu_temp is None:
        temps = [x["valor"] for x in s if _es_cpu(x) and x["tipo"] == "Temperature" and x["valor"]]
        cpu_temp = max(temps) if temps else None

    vram_usada = _buscar(s, _es_gpu, "SmallData", ["GPU Memory Used", "D3D Dedicated Memory Used"])
    vram_total = _buscar(s, _es_gpu, "SmallData", ["GPU Memory Total"])

    ram_usada = _buscar(s, _es_ram, "Data", ["Memory Used", "Physical Memory Used", "Used"])
    ram_libre = _buscar(s, _es_ram, "Data", ["Memory Available", "Physical Memory Available", "Available"])

    ventiladores = []
    for x in s:
        if x["tipo"] == "Fan" and x["valor"] is not None:
            nombre = x["nombre"]
            if _es_gpu(x) and "gpu" not in nombre.lower():
                nombre = "GPU " + nombre
            ventiladores.append({"nombre": nombre,
                                 "rpm": round(x["valor"])})

    return {
        "fuente": "LibreHardwareMonitor",
        "cpu": {
            "nombre": cpu_nombre,
            "uso": _buscar(s, _es_cpu, "Load", ["CPU Total", "Total"]),
            "temp": cpu_temp,
            "potencia": _buscar(s, _es_cpu, "Power", ["CPU Package", "Package"]),
        },
        "gpu": {
            "nombre": gpu_nombre,
            "uso": _buscar(s, _es_gpu, "Load", ["GPU Core", "D3D 3D"]),
            "temp": _buscar(s, _es_gpu, "Temperature", ["GPU Core", "GPU Hot Spot"]),
            "vram_usada": vram_usada,
            "vram_total": vram_total,
            "potencia": _buscar(s, _es_gpu, "Power", ["GPU Package", "GPU Power"]),
        },
        "ram": {
            "usada": ram_usada,
            "total": (ram_usada + ram_libre) if ram_usada is not None and ram_libre is not None else None,
            "uso": _buscar(s, _es_ram, "Load", ["Memory", "Physical Memory"]),
        },
        "ventiladores": ventiladores,
        "fps": None,
    }


# ---------------------------------------------------------------- plan B

class _TiemposCPU:
    def __init__(self):
        self.anterior = None

    def uso(self):
        import ctypes
        from ctypes import wintypes
        idle, kern, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))

        def v(ft):
            return (ft.dwHighDateTime << 32) | ft.dwLowDateTime
        ahora = (v(idle), v(kern), v(user))
        res = None
        if self.anterior:
            di, dk, du = (a - b for a, b in zip(ahora, self.anterior))
            total = dk + du
            res = round(100.0 * (total - di) / total, 1) if total else None
        self.anterior = ahora
        return res


_tiempos = _TiemposCPU()


def _ram_windows():
    import ctypes

    class MEM(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MEM()
    m.dwLength = ctypes.sizeof(MEM)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    gb = 1024 ** 3
    return {"usada": round((m.ullTotalPhys - m.ullAvailPhys) / gb, 1),
            "total": round(m.ullTotalPhys / gb, 1), "uso": float(m.dwMemoryLoad)}


def _nvidia_smi():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total,fan.speed,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, creationflags=SIN_VENTANA).stdout
        p = [x.strip() for x in out.strip().split("\n")[0].split(",")]
        return {"nombre": p[0], "uso": _numero(p[1]), "temp": _numero(p[2]),
                "vram_usada": _numero(p[3]), "vram_total": _numero(p[4]),
                "ventilador_pct": _numero(p[5]), "potencia": _numero(p[6])}
    except Exception:  # noqa: BLE001
        return None


def plan_b():
    datos = {"fuente": "Windows + nvidia-smi (abre LibreHardwareMonitor para ver temperaturas)",
             "cpu": {"nombre": "CPU", "uso": None, "temp": None},
             "gpu": {}, "ram": {}, "ventiladores": [], "fps": None}
    if ES_WINDOWS:
        datos["cpu"]["uso"] = _tiempos.uso()
        datos["ram"] = _ram_windows()
    gpu = _nvidia_smi()
    if gpu:
        pct = gpu.pop("ventilador_pct", None)
        datos["gpu"] = gpu
        if pct is not None:
            datos["ventiladores"].append({"nombre": "GPU", "pct": pct})
    return datos


# ---------------------------------------------------------------- API

class MonitorHardware:
    def __init__(self, lhm_url):
        self.lhm_url = lhm_url
        self._cache = None
        self._cuando = 0
        self._lock = threading.Lock()
        self._aviso_dado = False

    def leer(self):
        with self._lock:
            if self._cache and time.time() - self._cuando < 0.9:
                return self._cache
            try:
                with urllib.request.urlopen(self.lhm_url, timeout=1.5) as r:
                    datos = resumir_lhm(json.loads(r.read().decode("utf-8")))
                if ES_WINDOWS:
                    # La RAM se lee siempre de Windows: es la misma cifra que el Administrador de tareas
                    datos["ram"] = _ram_windows()
                self._aviso_dado = False
            except Exception as e:  # noqa: BLE001
                if not self._aviso_dado:
                    log.warning("No puedo leer LibreHardwareMonitor (%s). Uso el plan B.", e)
                    self._aviso_dado = True
                datos = plan_b()
            datos["hora"] = time.time()
            self._cache, self._cuando = datos, time.time()
            return datos
