import tempfile
import unittest
from pathlib import Path

from waybill import zones


class ZonesTest(unittest.TestCase):
    def setUp(self):
        self.zones = zones.Zones()

    def test_every_postcode_has_a_zone(self):
        self.assertEqual(len(self.zones.rows), 5000)

    def test_zone_is_a_number_from_one_to_eight(self):
        self.assertTrue(all(1 <= self.zones.lookup(str(p)) <= 8 for p in range(10000, 15000, 100)))

    def test_unknown_postcode(self):
        with self.assertRaises(KeyError):
            self.zones.lookup("99999")

    def test_first_and_last(self):
        self.assertTrue(self.zones.lookup("10000") and self.zones.lookup("14999"))

    def test_duplicate_postcode_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "z.csv"
            f.write_text("postcode,zone\n10000,1\n10000,2\n")
            with self.assertRaises(ValueError):
                zones.Zones(f)
