import tempfile
import unittest

from refunddesk.day import Day
from refunddesk.intake import take


class IntakeTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.day = Day(d.name)

    def test_fourth_refund_is_parked(self):
        ids = [take(self.day, {"ref": f"A-{n}", "amount": 10 + n}, lambda c: "looks fine", 1000 + n) for n in range(4)]
        desk = self.day.desk()
        self.assertEqual([r["id"] for r in desk["queue"]], ids[:3])
        self.assertEqual([r["id"] for r in desk["parked"]], ids[3:])
        self.assertEqual([e["type"] for e in self.day.events()], ["screened", "queued"] * 3 + ["screened"])
