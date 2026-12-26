import unittest

from gaugebox.summary import summary


def session(*readings, station="harbour"):
    return {"station": station, "readings": [{"at": at, "c": c} for at, c in readings]}


class SummaryTest(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(summary(session((0, 3.2), (600, 14.75), (1200, 9))), ["harbour", "readings: 3", "low 3.2 high 14.8"])

    def test_negative(self):
        self.assertEqual(summary(session((0, -3.25), (600, -11)))[2], "low -11.0 high -3.2")

    def test_empty(self):
        self.assertEqual(summary(session()), ["harbour", "readings: 0"])
