import unittest

from seating.picker import best_available
from seating.plan import Seat


def row(name, free):
    """A row drawn as text: `.` is free, `x` is taken."""
    return [Seat(name, n, c == "x") for n, c in enumerate(free, 1)]


class BestAvailableTest(unittest.TestCase):
    def labels(self, seats, party):
        found = best_available(seats, party)
        return found and [s.label for s in found]

    def test_front_row_first(self):
        self.assertEqual(self.labels(row("B", "....") + row("A", "x..x"), 2), ["A2", "A3"])

    def test_a_taken_seat_splits_the_row(self):
        self.assertEqual(self.labels(row("A", "..x...."), 3), ["A4", "A5", "A6"])

    def test_a_party_stays_in_one_row(self):
        self.assertIsNone(self.labels(row("A", "xx..") + row("B", "..xx"), 3))
