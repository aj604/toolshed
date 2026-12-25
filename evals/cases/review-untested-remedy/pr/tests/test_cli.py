import contextlib
import io
import tempfile
import unittest
from pathlib import Path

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

    def test_list_shows_the_desk_first_then_parked(self):
        self.fill(5)
        code, out, _ = self.cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "R-1    at desk      10.00  A-100",
            "R-2    at desk      10.25  A-101",
            "R-3    at desk      10.50  A-102",
            "R-4    parked       10.75  A-103",
            "R-5    parked       11.00  A-104",
        ])

    def test_show_at_desk(self):
        self.fill(3)
        code, out, _ = self.cli("show", "R-2")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["id:     R-2", "state:  at desk", "order:  A-101", "amount: 10.25", "note:   note for A-101"])

    def test_show_parked(self):
        self.fill(4)
        code, out, _ = self.cli("show", "R-4")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[:4], ["id:     R-4", "state:  parked", "order:  A-103", "amount: 10.75"])

    def test_show_unknown_or_resolved(self):
        self.fill(2)
        self.cli("resolve", "R-1", "approve", "--clerk", "kim")
        for refund_id in ("R-1", "R-9"):
            self.assertEqual(self.cli("show", refund_id), (1, "", f"no open refund {refund_id}\n"))

    def test_list_and_show_write_nothing(self):
        self.fill(5)
        before = {p.name: p.read_bytes() for p in Path(self.day.folder).iterdir()}
        self.cli("list")
        self.cli("show", "R-1")
        self.cli("show", "R-4")
        self.assertEqual({p.name: p.read_bytes() for p in Path(self.day.folder).iterdir()}, before)
