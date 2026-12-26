"""Named sets of devices."""
from beacon.hub import HUB

LIMIT = 90


class GroupFull(Exception):
    pass


class Group:
    def __init__(self, name):
        self.name = name
        self.members = {}

    def join(self, device_name):
        if len(self.members) >= LIMIT:
            raise GroupFull(self.name)
        device = HUB.connect(device_name)
        self.members[device_name] = device
        return device

    def leave(self, device_name):
        self.members.pop(device_name)

    def silent(self):
        return [name for name, d in self.members.items() if d.last_ping is None]
