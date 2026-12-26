import unittest

from tally import store


class StoreTest(unittest.TestCase):
    def test_numbers_follow_on(self):
        data = {"invoices": [], "schedules": []}
        self.assertEqual(store.add_invoice(data, "acme", 100, "2026-01-01"), 1)
        self.assertEqual(store.add_invoice(data, "acme", 100, "2026-01-02"), 2)


if __name__ == "__main__":
    unittest.main()
