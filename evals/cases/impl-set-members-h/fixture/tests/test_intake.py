import contextlib
import io
import os
import tempfile
import unittest

from seedbank.cli import main

LEDGER = """# spring intake
seed S-104 taxon='Acer campestre' origin='Box Hill' retest_days=900

seed S-105 taxon='Briza media' origin=Malham
"""


class IntakeTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".txt")
        os.close(fd)
        self.addCleanup(os.unlink, self.path)
        self.write(LEDGER)

    def write(self, text):
        with open(self.path, "w") as fh:
            fh.write(text)

    def text(self):
        with open(self.path) as fh:
            return fh.read()

    def seedbank(self, command, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([command, self.path, *argv])
        return code, out.getvalue(), err.getvalue()

    def test_list_fills_in_defaults(self):
        code, out, _ = self.seedbank("list")
        self.assertEqual(code, 0)
        self.assertIn("S-104.retest_days = 900\nS-104.send_max = 48\n", out)
        self.assertIn("S-105.retest_days = 1825\n", out)

    def test_amend_rewrites_one_line(self):
        code, _, _ = self.seedbank("amend", "S-105", "loans=closed")
        self.assertEqual(code, 0)
        self.assertEqual(self.text(), LEDGER.replace("origin=Malham", "origin=Malham loans=closed"))

    def test_label(self):
        _, out, _ = self.seedbank("label")
        self.assertIn("S-104 Acer campestre: test again after 900 days; anyone may ask, at most 48 pieces\n", out)

    def test_unknown_field_is_reported(self):
        self.write("seed S-1 taxon=a origin=b colour=red\nseed S-2 taxon=a origin=b\n")
        code, out, err = self.seedbank("list")
        self.assertEqual(code, 1)
        self.assertIn("S-1.colour: unknown field", err)
        self.assertIn("S-2.taxon = a", out)
