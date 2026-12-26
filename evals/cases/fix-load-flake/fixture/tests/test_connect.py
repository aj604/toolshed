import unittest

from beacon.hub import HUB, NameTaken


class ConnectTest(unittest.TestCase):
    def test_names_are_unique(self):
        HUB.connect("lamp")
        self.addCleanup(HUB.disconnect, "lamp")
        with self.assertRaises(NameTaken):
            HUB.connect("lamp")

    def test_names_are_sorted(self):
        for name in ("sensor-b", "sensor-a"):
            HUB.connect(name)
            self.addCleanup(HUB.disconnect, name)
        self.assertEqual(HUB.names(), ["sensor-a", "sensor-b"])
