import contextlib
import io
import json
import os
import tempfile
import unittest

from ledger.cli import main


class CliTest(unittest.TestCase):
    def run_cli(self, rows, *argv):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            json.dump(rows, fh)
        self.addCleanup(os.unlink, path)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([*argv, "--file", path])
        return code, out.getvalue()

    def test_batch(self):
        code, out = self.run_cli([{"id": "a", "payee": "x", "amount_cents": 1250}], "batch")
        self.assertEqual((code, out), (0, "batch 1: EUR 12.50 (1 payouts)\n"))
