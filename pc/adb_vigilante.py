"""Vigila el móvil por USB: cuando aparece, hace 'adb reverse' y evita que
la pantalla se apague mientras está enchufado."""
import logging
import os
import shutil
import subprocess
import sys
import threading
import time

log = logging.getLogger("panel.adb")
SIN_VENTANA = 0x08000000 if sys.platform == "win32" else 0
AQUI = os.path.dirname(os.path.abspath(__file__))


def buscar_adb(ruta_config=""):
    candidatos = [
        ruta_config,
        os.path.join(AQUI, "platform-tools", "adb.exe"),
        shutil.which("adb") or "",
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
        r"C:\platform-tools\adb.exe",
    ]
    for c in candidatos:
        if c and os.path.isfile(c):
            return c
    return None


class VigilanteADB(threading.Thread):
    def __init__(self, puerto, ajustes):
        super().__init__(daemon=True, name="adb")
        self.puerto = puerto
        self.ajustes = ajustes
        self.adb = buscar_adb(ajustes.get("ruta", ""))
        self.estado = {"adb": bool(self.adb), "dispositivos": {}}
        self._configurados = set()

    def _adb(self, *args, timeout=10):
        r = subprocess.run([self.adb] + list(args), capture_output=True, text=True,
                           timeout=timeout, creationflags=SIN_VENTANA)
        return r.stdout

    def _preparar(self, serie):
        regla = "tcp:%d" % self.puerto
        if regla not in self._adb("-s", serie, "reverse", "--list"):
            self._adb("-s", serie, "reverse", regla, regla)
            log.info("adb reverse activado en %s (localhost:%d)", serie, self.puerto)
        if serie not in self._configurados and self.ajustes.get("pantalla_siempre_encendida", True):
            # 7 = no apagar la pantalla cargando por corriente, USB o inalámbrica
            self._adb("-s", serie, "shell", "settings", "put", "global", "stay_on_while_plugged_in", "7")
            log.info("Pantalla siempre encendida activada en %s", serie)
        self._configurados.add(serie)

    def run(self):
        if not self.adb:
            log.warning("No encuentro adb.exe. Copia platform-tools dentro de la carpeta pc\\ "
                        "o pon la ruta en ajustes.json. La conexión por Wi-Fi sigue funcionando.")
            return
        log.info("Usando %s", self.adb)
        try:
            self._adb("start-server", timeout=30)
        except Exception as e:  # noqa: BLE001
            log.warning("adb start-server: %s", e)
        while True:
            try:
                vistos = {}
                for linea in self._adb("devices").splitlines()[1:]:
                    partes = linea.split()
                    if len(partes) >= 2:
                        vistos[partes[0]] = partes[1]
                for serie, est in vistos.items():
                    if est == "device":
                        self._preparar(serie)
                    elif est == "unauthorized" and self.estado["dispositivos"].get(serie) != est:
                        log.warning("El móvil %s pide permiso: acepta la huella del PC en la pantalla del móvil.", serie)
                self._configurados &= set(s for s, e in vistos.items() if e == "device")
                self.estado["dispositivos"] = vistos
            except Exception as e:  # noqa: BLE001
                log.warning("Error con adb: %s", e)
            time.sleep(8)
