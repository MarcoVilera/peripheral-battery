from .ajazz_ak820pro import AjazzAK820Pro
from .base import DeviceError, Driver, Status
from .fantech_wg9rd import FantechKanataWG9RD

# Drivers soportados. Para agregar un dispositivo, crea su modulo y suma su clase aca.
DRIVERS = [FantechKanataWG9RD(), AjazzAK820Pro()]

__all__ = ["DRIVERS", "DeviceError", "Driver", "Status"]
