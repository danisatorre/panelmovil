"""FPS del juego en primer plano usando PresentMon (herramienta gratuita de Intel).

PresentMon se ejecuta en segundo plano y escribe una línea CSV por cada fotograma
que presenta cualquier programa. Aquí nos quedamos con los del programa que está
en primer plano y calculamos sus FPS del último segundo.

Necesita que tu usuario esté en el grupo "Usuarios del registro de rendimiento"
(lo hace instalar.ps1) o ejecutarse como administrador.
"""
import collections
import glob
import logging
import os
import subprocess
import sys
import threading
import time

log = logging.getLogger("panel.fps")
ES_WINDOWS = sys.platform == "win32"
SIN_VENTANA = 0x08000000 if ES_WINDOWS else 0
AQUI = os.path.dirname(os.path.abspath(__file__))

# Programas que presentan fotogramas pero no interesan
IGNORAR = {"dwm.exe", "<error>", "presentmon.exe"}


def buscar_presentmon(ruta_config=""):
    if ruta_config and os.path.isfile(ruta_config):
        return ruta_config
    candidatos = sorted(glob.glob(os.path.join(AQUI, "presentmon", "PresentMon*.exe")))
    return candidatos[-1] if candidatos else None


def pid_primer_plano():
    if not ES_WINDOWS:
        return None
    import ctypes
    from ctypes import wintypes
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value or None


class MonitorFPS(threading.Thread):
    def __init__(self, ruta=""):
        super().__init__(daemon=True, name="fps")
        self.exe = buscar_presentmon(ruta)
        self._frames = {}       # pid -> deque[ms entre fotogramas]
        self._ultimo = {}       # pid -> momento del último fotograma recibido
        self._nombre = {}       # pid -> nombre del ejecutable
        self._lock = threading.Lock()
        self.error = None if self.exe else "PresentMon no instalado"

    # -- lectura
    def leer(self):
        """Devuelve (fps, nombre_app) del programa en primer plano, o (None, None)."""
        ahora = time.time()
        with self._lock:
            pid = pid_primer_plano()
            if pid not in self._frames or ahora - self._ultimo.get(pid, 0) > 2:
                return None, None
            muestras = list(self._frames[pid])
            nombre = self._nombre.get(pid)
        # media de los fotogramas que suman el último segundo
        total, n = 0.0, 0
        for ms in reversed(muestras):
            if ms <= 0:
                continue
            total += ms
            n += 1
            if total >= 1000:
                break
        if not n or not total:
            return None, nombre
        return round(1000.0 * n / total), nombre

    # -- hilo
    def _bucle(self):
        args = [self.exe, "--output_stdout", "--no_console_stats", "--stop_existing_session",
                "--session_name", "PanelMovil", "--no_track_input", "--no_track_gpu"]
        for ex in IGNORAR:
            if ex.endswith(".exe"):
                args += ["--exclude", ex]
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, errors="replace", creationflags=SIN_VENTANA)
        cab = None
        mensajes = collections.deque(maxlen=10)  # líneas que no son CSV (errores)
        for linea in proc.stdout:
            partes = linea.rstrip("\r\n").split(",")
            if cab is None:
                nombres = [p.strip().lower() for p in partes]
                col_ms = next((c for c in ("msbetweenpresents", "msbetweenappstart", "frametime")
                               if c in nombres), None)
                if not col_ms or "application" not in nombres or "processid" not in nombres:
                    if linea.strip():
                        mensajes.append(linea.strip())
                    continue
                cab = (nombres.index("application"), nombres.index("processid"), nombres.index(col_ms))
                log.info("PresentMon funcionando (%s)", os.path.basename(self.exe))
                self.error = None
                continue
            try:
                app, pid, ms = partes[cab[0]], int(partes[cab[1]]), float(partes[cab[2]])
            except (ValueError, IndexError):
                if len(partes) < 3 and linea.strip():
                    mensajes.append(linea.strip())
                continue
            if app.lower() in IGNORAR:
                continue
            with self._lock:
                d = self._frames.get(pid)
                if d is None:
                    d = self._frames[pid] = collections.deque(maxlen=1000)
                    self._nombre[pid] = app
                d.append(ms)
                self._ultimo[pid] = time.time()
                # limpia procesos que ya no dibujan
                if len(self._frames) > 50:
                    viejos = [p for p, t in self._ultimo.items() if time.time() - t > 30]
                    for p in viejos:
                        self._frames.pop(p, None)
                        self._ultimo.pop(p, None)
                        self._nombre.pop(p, None)
        proc.wait()
        err = " | ".join(mensajes)
        if "access denied" in err.lower() or "acceso denegado" in err.lower():
            self.error = "Sin permiso: cierra sesión en Windows y vuelve a entrar"
        else:
            self.error = "PresentMon se ha cerrado"
        log.warning("PresentMon terminó (código %s): %s", proc.returncode, err[-300:])

    def run(self):
        if not self.exe:
            log.info("PresentMon no encontrado en pc\\presentmon\\: el panel no mostrará FPS.")
            return
        while True:
            try:
                self._bucle()
            except Exception as e:  # noqa: BLE001
                self.error = str(e)
                log.warning("Error con PresentMon: %s", e)
            time.sleep(15)
