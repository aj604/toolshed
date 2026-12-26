import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from seating.cli import main


class PickTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.plan = Path(folder.name) / "plan.csv"
        self.plan.write_text("row,number,taken\nA,1,yes\nA,2,no\nA,3,no\n")

    def pick(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["pick", "--plan", str(self.plan), *argv])
        return code, out.getvalue()

    def test_prints_the_seats(self):
        self.assertEqual(self.pick("--party", "2"), (0, "A: 2 3\n"))

    def test_no_room(self):
        self.assertEqual(self.pick("--party", "3"), (1, "no 3 seats together\n"))
