"""Ejecuta las acciones de la botonera en Windows.

Solo usa la librería estándar de Python (ctypes para el teclado).
"""
import glob
import logging
import os
import subprocess
import sys
import time

log = logging.getLogger("panel.acciones")

ES_WINDOWS = sys.platform == "win32"
SIN_VENTANA = 0x08000000 if ES_WINDOWS else 0  # CREATE_NO_WINDOW


# ---------------------------------------------------------------- teclado

VK = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "enter": 0x0D, "esc": 0x1B, "tab": 0x09, "espacio": 0x20, "space": 0x20,
    "backspace": 0x08, "supr": 0x2E, "delete": 0x2E, "insert": 0x2D,
    "inicio": 0x24, "home": 0x24, "fin": 0x23, "end": 0x23,
    "repag": 0x21, "pageup": 0x21, "avpag": 0x22, "pagedown": 0x22,
    "izquierda": 0x25, "left": 0x25, "arriba": 0x26, "up": 0x26,
    "derecha": 0x27, "right": 0x27, "abajo": 0x28, "down": 0x28,
    "printscreen": 0x2C, "imprpant": 0x2C,
    # En el teclado español la tecla Ñ es VK_OEM_3 (la misma que ` en el teclado inglés)
    "ñ": 0xC0, "oem3": 0xC0,
    "volumen_mas": 0xAF, "volumen_menos": 0xAE, "silenciar": 0xAD,
    "siguiente": 0xB0, "anterior": 0xB1, "detener": 0xB2, "play_pausa": 0xB3,
}
for _n in range(1, 25):
    VK["f%d" % _n] = 0x6F + _n

# Teclas que Windows trata como "extendidas"
EXTENDIDAS = {0x5B, 0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28,
              0x2C, 0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3}


def _codigo_tecla(nombre):
    nombre = nombre.strip().lower()
    if nombre in VK:
        return VK[nombre]
    if len(nombre) == 1 and (nombre.isalpha() or nombre.isdigit()):
        return ord(nombre.upper())
    raise ValueError("Tecla desconocida: %r" % nombre)


def pulsar_atajo(atajo):
    """Pulsa una combinación tipo 'ctrl+shift+m' o 'play_pausa'."""
    teclas = [_codigo_tecla(t) for t in atajo.split("+") if t.strip()]
    if not ES_WINDOWS:
        log.info("(simulado) atajo %s", atajo)
        return
    import ctypes
    user32 = ctypes.windll.user32
    KEYUP, EXT = 0x0002, 0x0001

    def evento(vk, arriba):
        flags = (KEYUP if arriba else 0) | (EXT if vk in EXTENDIDAS else 0)
        scan = user32.MapVirtualKeyW(vk, 0)
        user32.keybd_event(vk, scan, flags, 0)

    for vk in teclas:
        evento(vk, False)
        time.sleep(0.02)
    time.sleep(0.05)
    for vk in reversed(teclas):
        evento(vk, True)
        time.sleep(0.02)


# ---------------------------------------------------------------- abrir

_cache_apps = {}


def _carpetas_menu_inicio():
    return [
        os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
        os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), r"Microsoft\Windows\Start Menu\Programs"),
        os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"),
    ]


def _buscar_app(nombre):
    """Busca un acceso directo del menú Inicio, o una app de la Tienda, por su nombre."""
    clave = nombre.lower()
    if clave in _cache_apps:
        return _cache_apps[clave]
    encontrado = None
    # 1) accesos directos .lnk (coincidencia exacta primero, luego parcial)
    candidatos = []
    for carpeta in _carpetas_menu_inicio():
        candidatos += glob.glob(os.path.join(carpeta, "**", "*.lnk"), recursive=True)
    for exacto in (True, False):
        for ruta in candidatos:
            base = os.path.splitext(os.path.basename(ruta))[0].lower()
            if (base == clave) if exacto else (clave in base and "uninstall" not in base and "desinstalar" not in base):
                encontrado = ("archivo", ruta)
                break
        if encontrado:
            break
    # 2) apps instaladas desde la Tienda / MSIX (Get-StartApps)
    if not encontrado and ES_WINDOWS:
        try:
            ps = ("Get-StartApps | Where-Object { $_.Name -like '*%s*' } | "
                  "Select-Object -First 1 -ExpandProperty AppID") % nombre.replace("'", "")
            salida = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                                    capture_output=True, text=True, timeout=15,
                                    creationflags=SIN_VENTANA).stdout.strip()
            if salida:
                encontrado = ("appid", salida)
        except Exception as e:  # noqa: BLE001
            log.warning("Get-StartApps falló: %s", e)
    if encontrado:
        _cache_apps[clave] = encontrado
    return encontrado


def abrir(valor):
    valor = os.path.expandvars(valor)
    es_url = "://" in valor or valor.endswith(":")
    if not ES_WINDOWS:
        log.info("(simulado) abrir %s", valor)
        return
    if es_url or os.path.exists(valor):
        os.startfile(valor)
        return
    # ¿es un ejecutable del PATH, como explorer.exe o notepad?
    if valor.lower().endswith(".exe"):
        subprocess.Popen([valor], creationflags=0)
        return
    app = _buscar_app(valor)
    if not app:
        raise RuntimeError("No encuentro '%s' en el menú Inicio. Pon la ruta completa en botones.json." % valor)
    tipo, dato = app
    if tipo == "archivo":
        os.startfile(dato)
    else:
        subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + dato])


# ---------------------------------------------------------------- comandos

def comando(linea):
    if not ES_WINDOWS:
        log.info("(simulado) comando %s", linea)
        return
    subprocess.Popen(linea, shell=True, creationflags=SIN_VENTANA)


def script(ruta):
    ruta = os.path.expandvars(ruta)
    if not os.path.exists(ruta):
        raise RuntimeError("No existe el script: %s" % ruta)
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".ps1":
        args = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ruta]
    elif ext == ".py":
        args = [sys.executable, ruta]
    else:
        args = ["cmd", "/c", ruta]
    if not ES_WINDOWS:
        log.info("(simulado) script %s", args)
        return
    subprocess.Popen(args, cwd=os.path.dirname(ruta), creationflags=SIN_VENTANA)


def ejecutar(boton, deshacer=False):
    """Ejecuta un botón de botones.json. Devuelve un mensaje para el móvil."""
    if deshacer:
        comando(boton["deshacer"])
        return "Deshecho"
    accion = boton.get("accion")
    valor = boton.get("valor", "")
    if accion == "abrir":
        abrir(valor)
    elif accion == "atajo":
        pulsar_atajo(valor)
    elif accion == "comando":
        comando(valor)
    elif accion == "script":
        script(valor)
    elif accion == "aviso":
        return valor
    else:
        raise RuntimeError("Acción desconocida: %s" % accion)
    return "OK"


def validar(botones):
    """Avisa en el registro de botones mal configurados (al arrancar)."""
    for i, b in enumerate(botones):
        try:
            if b.get("accion") == "atajo":
                for t in b.get("valor", "").split("+"):
                    _codigo_tecla(t)
            elif b.get("accion") == "abrir" and ES_WINDOWS:
                v = os.path.expandvars(b.get("valor", ""))
                if "://" not in v and not v.lower().endswith(".exe") and not os.path.exists(v):
                    if not _buscar_app(v):
                        log.warning("Botón %d (%s): no encuentro '%s'", i, b.get("texto"), v)
        except Exception as e:  # noqa: BLE001
            log.warning("Botón %d (%s): %s", i, b.get("texto"), e)
