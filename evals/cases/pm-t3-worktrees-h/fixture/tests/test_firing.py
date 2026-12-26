import unittest

from kilnlog import firing


class Firing(unittest.TestCase):
    def test_records_the_highest_temperature(self):
        self.assertEqual(firing.firing("front", 1222, [20, 1218, 900])["reached"], 1218)
