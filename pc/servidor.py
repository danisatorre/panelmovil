"""Servidor del Panel Móvil.

Sirve la web del panel y una pequeña API para el móvil:
  GET  /api/botones          lista de botones (sin los comandos)
  POST /api/boton/<n>        ejecuta el botón n  {"confirmado": true, "deshacer": false}
  GET  /api/hardware         datos de CPU, GPU, RAM y ventiladores
  GET  /api/estado           estado del propio servidor (adb, versión)

Solo usa la librería estándar de Python. Arráncalo con:  pythonw servidor.py
"""
import hmac
import ipaddress
import json
import logging
import logging.handlers
import mimetypes
import os
import secrets
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import acciones  # noqa: E402
from adb_vigilante import VigilanteADB  # noqa: E402
from fps import MonitorFPS  # noqa: E402
from hardware import MonitorHardware  # noqa: E402

VERSION = "1.0"
RUTA_AJUSTES = os.path.join(AQUI, "config", "ajustes.json")
RUTA_AJUSTES_EJEMPLO = os.path.join(AQUI, "config", "ajustes.ejemplo.json")
RUTA_BOTONES = os.path.join(AQUI, "config", "botones.json")
CARPETA_WEB = os.path.join(AQUI, "web")

# ---------------------------------------------------------------- registro
log = logging.getLogger("panel")
log.setLevel(logging.INFO)
_fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
_fich = logging.handlers.RotatingFileHandler(os.path.join(AQUI, "registro.log"),
                                             maxBytes=1_000_000, backupCount=2, encoding="utf-8")
_fich.setFormatter(_fmt)
log.addHandler(_fich)
if sys.stdout is not None:  # con pythonw no hay consola
    _cons = logging.StreamHandler(sys.stdout)
    _cons.setFormatter(_fmt)
    log.addHandler(_cons)


# ---------------------------------------------------------------- ajustes
def leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def cargar_ajustes():
    if not os.path.isfile(RUTA_AJUSTES):  # primer arranque
        shutil.copyfile(RUTA_AJUSTES_EJEMPLO, RUTA_AJUSTES)
    aj = leer_json(RUTA_AJUSTES)
    if not aj.get("token"):
        aj["token"] = secrets.token_urlsafe(9)
        with open(RUTA_AJUSTES, "w", encoding="utf-8") as f:
            json.dump(aj, f, indent=2, ensure_ascii=False)
        log.info("Token nuevo generado y guardado en config/ajustes.json")
    return aj


AJ = cargar_ajustes()
REDES = [ipaddress.ip_network(r) for r in AJ.get("redes_permitidas", ["127.0.0.0/8", "192.168.0.0/16"])]
HW = MonitorHardware(AJ.get("lhm_url", "http://127.0.0.1:8085/data.json"))
ADB = VigilanteADB(AJ.get("puerto", 8765), AJ.get("adb", {}))
FPS = MonitorFPS(AJ.get("presentmon", ""))


def leer_botones():
    """Se relee en cada petición para que los cambios se vean sin reiniciar."""
    return leer_json(RUTA_BOTONES)


# ---------------------------------------------------------------- bloqueo por fallos
_fallos = {}
_fallos_lock = threading.Lock()


def demasiados_fallos(ip):
    with _fallos_lock:
        lista = [t for t in _fallos.get(ip, []) if time.time() - t < 300]
        _fallos[ip] = lista
        return len(lista) >= 10


def apuntar_fallo(ip):
    with _fallos_lock:
        _fallos.setdefault(ip, []).append(time.time())


# ---------------------------------------------------------------- HTTP
TIPOS = {".html": "text/html", ".js": "application/javascript", ".css": "text/css",
         ".png": "image/png", ".svg": "image/svg+xml", ".json": "application/json",
         ".webmanifest": "application/manifest+json", ".ico": "image/x-icon"}


class Manejador(BaseHTTPRequestHandler):
    server_version = "PanelMovil/" + VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # silencia el registro de cada petición
        pass

    # -- utilidades
    def _ip_permitida(self):
        try:
            ip = ipaddress.ip_address(self.client_address[0])
            if ip.version == 6 and ip.ipv4_mapped:
                ip = ip.ipv4_mapped
            return any(ip in red for red in REDES)
        except ValueError:
            return False

    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8", cache=False):
        if isinstance(cuerpo, (dict, list)):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False)
        if isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _token_ok(self):
        ip = self.client_address[0]
        if demasiados_fallos(ip):
            return False
        dado = self.headers.get("X-Token") or parse_qs(urlparse(self.path).query).get("token", [""])[0]
        if hmac.compare_digest(dado.encode(), AJ["token"].encode()):
            return True
        apuntar_fallo(ip)
        log.warning("Token incorrecto desde %s", ip)
        return False

    def _cuerpo_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > 10000:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError:
            return {}

    # -- rutas
    def do_GET(self):
        if not self._ip_permitida():
            return self._enviar(403, {"error": "Solo red local"})
        ruta = urlparse(self.path).path
        if ruta.startswith("/api/"):
            if not self._token_ok():
                return self._enviar(401, {"error": "Token incorrecto"})
            try:
                if ruta == "/api/botones":
                    cfg = leer_botones()
                    publicos = [{"texto": b.get("texto", ""), "icono": b.get("icono", ""),
                                 "color": b.get("color", "#333"), "confirmar": b.get("confirmar") or "",
                                 "deshacer": bool(b.get("deshacer"))} for b in cfg.get("botones", [])]
                    return self._enviar(200, {"columnas": cfg.get("columnas", 4), "botones": publicos,
                                              "modo_noche": AJ.get("modo_noche", {})})
                if ruta == "/api/hardware":
                    datos = dict(HW.leer())
                    datos["fps"], datos["fps_app"] = FPS.leer()
                    datos["fps_error"] = FPS.error
                    return self._enviar(200, datos)
                if ruta == "/api/estado":
                    return self._enviar(200, {"version": VERSION, "adb": ADB.estado, "hora": time.time()})
            except Exception as e:  # noqa: BLE001
                log.exception("Error en %s", ruta)
                return self._enviar(500, {"error": str(e)})
            return self._enviar(404, {"error": "No existe"})
        return self._estatico(ruta)

    def do_POST(self):
        if not self._ip_permitida():
            return self._enviar(403, {"error": "Solo red local"})
        if not self._token_ok():
            return self._enviar(401, {"error": "Token incorrecto"})
        ruta = urlparse(self.path).path
        if ruta.startswith("/api/boton/"):
            try:
                n = int(ruta[len("/api/boton/"):])
                botones = leer_botones().get("botones", [])
                if not 0 <= n < len(botones):
                    raise IndexError
            except (ValueError, IndexError):
                return self._enviar(404, {"error": "Ese botón no existe"})
            b = botones[n]
            datos = self._cuerpo_json()
            deshacer = bool(datos.get("deshacer"))
            if deshacer and not b.get("deshacer"):
                return self._enviar(400, {"error": "Este botón no se puede deshacer"})
            if b.get("confirmar") and not deshacer and datos.get("confirmado") is not True:
                return self._enviar(409, {"error": "Hace falta confirmar"})
            try:
                msg = acciones.ejecutar(b, deshacer=deshacer)
                log.info("Botón %d (%s)%s desde %s", n, b.get("texto"), " [deshacer]" if deshacer else "",
                         self.client_address[0])
                return self._enviar(200, {"ok": True, "mensaje": msg})
            except Exception as e:  # noqa: BLE001
                log.warning("Botón %d (%s) falló: %s", n, b.get("texto"), e)
                return self._enviar(500, {"ok": False, "error": str(e)})
        return self._enviar(404, {"error": "No existe"})

    def _estatico(self, ruta):
        if ruta == "/":
            ruta = "/index.html"
        completa = os.path.normpath(os.path.join(CARPETA_WEB, ruta.lstrip("/")))
        if not completa.startswith(CARPETA_WEB + os.sep) or not os.path.isfile(completa):
            return self._enviar(404, "No existe", "text/plain; charset=utf-8")
        # tabla propia: en Windows el registro a veces sirve .js como text/plain
        ext = os.path.splitext(completa)[1].lower()
        tipo = TIPOS.get(ext) or mimetypes.guess_type(completa)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo.endswith(("javascript", "json")):
            tipo += "; charset=utf-8"
        with open(completa, "rb") as f:
            # iconos en caché; html/js/css siempre frescos para ver los cambios
            return self._enviar(200, f.read(), tipo, cache=completa.endswith(".png"))


def main():
    puerto = AJ.get("puerto", 8765)
    try:
        acciones.validar(leer_botones().get("botones", []))
    except Exception as e:  # noqa: BLE001
        log.error("botones.json tiene un error: %s", e)
    if AJ.get("adb", {}).get("activado", True):
        ADB.start()
    FPS.start()
    servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Manejador)
    servidor.daemon_threads = True
    log.info("Panel Móvil %s escuchando en el puerto %d", VERSION, puerto)
    log.info("Primera vez en el móvil: http://localhost:%d/?token=%s", puerto, AJ["token"])
    servidor.serve_forever()


if __name__ == "__main__":
    main()
