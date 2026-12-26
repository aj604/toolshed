import unittest

from routebench import generate


class NightShift(unittest.TestCase):
    def setUp(self):
        self.scenario = generate.load("scenarios/night_shift.toml")

    def test_order_count(self):
        self.assertEqual(len(generate.orders(self.scenario)), 90)

    def test_same_seed_same_orders(self):
        self.assertEqual(generate.orders(self.scenario), generate.orders(self.scenario))
