import unittest

from choirdesk import rehearsals


class Rehearsals(unittest.TestCase):
    def test_past_dates_are_left_out(self):
        self.assertEqual(rehearsals.upcoming([3, 1, 2], 2), [2, 3])
