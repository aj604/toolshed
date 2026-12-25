import contextlib
import io
import os
import tempfile
import unittest

from shelf.cli import main
from shelf.store import read_items, write_items


class ShelfCase(unittest.TestCase):
    """A shelf file with three items, and a way to run commands on it."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "shelf.json")
        write_items(self.path, [
            {"id": 1, "title": "Drill", "tags": ["tools"], "added": "2025-01-10"},
            {"id": 2, "title": "Paint", "tags": [], "added": "2025-06-02"},
            {"id": 3, "title": "Saw", "tags": ["tools"], "added": "2026-02-20"},
        ])

    def shelf(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--file", self.path, *argv])
        return code, out.getvalue()

    def ids(self):
        return [i["id"] for i in read_items(self.path)]
