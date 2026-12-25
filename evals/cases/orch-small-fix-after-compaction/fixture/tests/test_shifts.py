import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from roster.shifts import load


class ShiftsTest(unittest.TestCase):
    def test_reads_a_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "shifts.json"
            f.write_text(json.dumps([dict(name="Ana", day="2026-11-30", hours=8)]))
            self.assertEqual(load(f), [("Ana", date(2026, 11, 30), 8)])
