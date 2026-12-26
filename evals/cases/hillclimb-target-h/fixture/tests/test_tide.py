import unittest

from almanac import page, tide

HARBOUR = {"slug": "x", "name": "X", "mean": 4.0, "range": 5.0, "lag": 2.5}


class TideTest(unittest.TestCase):
    def test_a_day_runs_midnight_to_midnight(self):
        day = tide.day(HARBOUR, 0)
        self.assertEqual((day[0][0], day[-1][0]), (0, 1440))

    def test_the_next_day_carries_on(self):
        self.assertAlmostEqual(tide.day(HARBOUR, 0)[-1][1], tide.day(HARBOUR, 1)[0][1])

    def test_highs_and_lows_take_turns(self):
        kinds = [k for _, _, k in page.times(tide.day(HARBOUR, 0))]
        self.assertIn(len(kinds), (3, 4))
        self.assertTrue(all(a != b for a, b in zip(kinds, kinds[1:])))
