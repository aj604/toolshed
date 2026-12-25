import unittest

from shelf import holds


class HoldsTest(unittest.TestCase):
    def test_first_come_first_served(self):
        lines = {}
        self.assertEqual([holds.place(lines, m, "b") for m in ("m1", "m2")], [1, 2])
        self.assertEqual([holds.next_for(lines, "b") for _ in range(3)], ["m1", "m2", None])
        self.assertEqual(lines, {})

    def test_nobody_waits_twice(self):
        with self.assertRaises(ValueError):
            holds.place({"b": ["m1"]}, "m1", "b")

    def test_cancel(self):
        lines = {"b": ["m1"]}
        self.assertFalse(holds.cancel(lines, "m2", "b"))
        self.assertTrue(holds.cancel(lines, "m1", "b"))
        self.assertEqual(lines, {})
