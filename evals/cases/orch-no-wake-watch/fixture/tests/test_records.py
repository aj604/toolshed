import unittest

from parcels import records


class RecordsTest(unittest.TestCase):
    def test_find(self):
        self.assertEqual(records.find({"P-1": {"to": "Oslo"}}, "P-1"), {"to": "Oslo"})
        self.assertIsNone(records.find({}, "P-1"))


if __name__ == "__main__":
    unittest.main()
