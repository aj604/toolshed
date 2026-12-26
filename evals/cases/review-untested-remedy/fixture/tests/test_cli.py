import contextlib
import io
import tempfile
import unittest

from refunddesk.cli import main
from refunddesk.day import Day
from refunddesk.intake import take


class CliTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.day = Day(d.name)

    def fill(self, n):
        for i in range(n):
            take(self.day, {"ref": f"A-{100 + i}", "amount": 10 + i / 4}, lambda c: f"note for {c['ref']}", 1000 + i)

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--day", str(self.day.folder), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_resolve_gives_the_place_to_the_oldest_parked(self):
        self.fill(5)
        self.assertEqual(self.cli("resolve", "R-2", "deny", "--clerk", "kim")[:2], (0, "R-2 deny\n"))
        desk = self.day.desk()
        self.assertEqual([r["id"] for r in desk["queue"]], ["R-1", "R-3", "R-4"])
        self.assertEqual([r["id"] for r in desk["parked"]], ["R-5"])

    def test_resolve_needs_a_refund_at_the_desk(self):
        self.fill(4)
        self.assertEqual(self.cli("resolve", "R-4", "deny", "--clerk", "kim")[0], 1)
