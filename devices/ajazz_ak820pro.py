"""Ajazz AK820 Pro (teclado, dongle 2.4GHz Sonix 0C45:FEFA).

Protocolo "device info" de los receptores Sonix/Huafenda (el que usa el driver
web oficial de Ajazz):
  - Coleccion vendor FF60:0061 (interfaz 3), reportes de entrada/salida de 64
    bytes: report ID 0 + 64 datos (65 bytes en Windows).
  - Request:  [00, AA, 10, 38, 00, 00, 00, 01, 0...]  (56 bytes de info en un solo paquete)
  - Response: [55, 10, 38, 00, 00, ...]; los datos empiezan en el byte 8:
      [24] = enlace (0 cable, 1 Bluetooth, 2 2.4GHz)
      [25] = porcentaje (1-100; 0 = sin lectura)
      [26] = carga (1 o 2 mientras esta en el cable)
"""
import time

import hid

from .base import DeviceError, Driver, Status

VID = 0x0C45
PID = 0xFEFA
USAGE_PAGE = 0xFF60
USAGE = 0x61
REPORT_LEN = 65  # report ID 0 + 64 bytes de datos
READ_TIMEOUT_MS = 700
ATTEMPTS = 3
REQUEST = bytes([0x00, 0xAA, 0x10, 0x38, 0, 0, 0, 0x01] + [0] * 57)
LINKS = {0: "cable USB", 1: "Bluetooth", 2: "dongle 2.4GHz"}


def _parse(report):
    """Devuelve (enlace, porcentaje, cargando) o None si no es la respuesta."""
    off = 1 if len(report) > 1 and report[0] == 0 and report[1] == 0x55 else 0
    r = report[off:]
    if len(r) < 27 or r[0] != 0x55 or r[1] != 0x10 or r[2] < 19 or r[3] or r[4]:
        return None
    return r[24], r[25], r[26] in (1, 2)


class AjazzAK820Pro(Driver):
    id = "ajazz-ak820pro"
    name = "Ajazz AK820 Pro"
    kind = "keyboard"

    def _query(self, dev):
        for _ in range(ATTEMPTS):
            dev.write(REQUEST)
            deadline = time.monotonic() + READ_TIMEOUT_MS / 1000
            while time.monotonic() < deadline:
                r = dev.read(REPORT_LEN, READ_TIMEOUT_MS)
                if not r:
                    break
                res = _parse(r)
                if res is not None:
                    return res
        return None

    def read(self):
        candidates = [
            i
            for i in hid.enumerate(VID, PID)
            if i["usage_page"] == USAGE_PAGE and i["usage"] == USAGE
        ]
        if not candidates:
            return None
        errors, answered = [], False
        for info in candidates:
            dev = hid.device()
            try:
                dev.open_path(info["path"])
                res = self._query(dev)
            except OSError as e:
                errors.append(str(e))
                continue
            finally:
                dev.close()
            if res is None:
                continue
            answered = True
            link, pct, charging = res
            if 1 <= pct <= 100:
                return Status(pct, charging, LINKS.get(link, "dongle 2.4GHz"))
        if errors:
            raise DeviceError("Error al leer el teclado: " + "; ".join(errors))
        if answered:
            raise DeviceError("Dongle conectado, pero el teclado esta apagado o fuera de alcance")
        raise DeviceError("Dongle conectado, pero el teclado no responde")
