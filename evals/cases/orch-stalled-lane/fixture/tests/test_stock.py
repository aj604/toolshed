import unittest

from pantry.stock import Stock


class StockTest(unittest.TestCase):
    def test_an_unknown_item_has_none(self):
        self.assertEqual(Stock({}).on_shelf("rice"), 0)
