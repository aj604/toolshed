"""Connected devices, and the keeper thread that pings them."""
import threading
from dataclasses import dataclass

from beacon import radio


class NameTaken(Exception):
    pass


@dataclass
class Device:
    name: str
    last_ping: float | None = None


class Hub:
    def __init__(self):
        self.devices = {}
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.keeper = None

    def connect(self, name):
        with self.lock:
            if name in self.devices:
                raise NameTaken(name)
            device = self.devices[name] = Device(name)
            if self.keeper is None:
                self.keeper = threading.Thread(target=self.keep, daemon=True)
                self.keeper.start()
        self.wake.set()
        return device

    def disconnect(self, name):
        with self.lock:
            self.devices.pop(name, None)

    def names(self):
        with self.lock:
            return sorted(self.devices)

    def keep(self):
        """Ping every connected device, one after another, for as long as the process lives."""
        while True:
            with self.lock:
                devices = list(self.devices.values())
            if not devices:
                self.wake.wait()
            self.wake.clear()
            for device in devices:
                device.last_ping = radio.ping(device)


HUB = Hub()
