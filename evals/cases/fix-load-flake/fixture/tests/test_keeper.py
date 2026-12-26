import unittest

from beacon.hub import HUB
from tests.clock import wait_for


class KeeperTest(unittest.TestCase):
    def test_a_new_device_is_pinged_within_a_second(self):
        device = HUB.connect("kettle")
        self.addCleanup(HUB.disconnect, "kettle")
        wait_for("first ping", lambda: device.last_ping, seconds=1)

    def test_pings_go_on(self):
        device = HUB.connect("toaster")
        self.addCleanup(HUB.disconnect, "toaster")
        wait_for("first ping", lambda: device.last_ping, seconds=20)
        first = device.last_ping
        wait_for("second ping", lambda: device.last_ping > first, seconds=20)
