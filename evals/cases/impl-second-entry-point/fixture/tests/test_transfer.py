import os

from shelf.store import read_items, write_items
from tests.support import ShelfCase


class TransferTest(ShelfCase):
    def test_export(self):
        target = os.path.join(self.folder, "copy.json")
        self.shelf("export", target)
        self.assertEqual(read_items(target), read_items(self.path))

    def test_import_adds_what_is_missing(self):
        source = os.path.join(self.folder, "more.json")
        write_items(source, [{"id": 3, "title": "Other", "tags": [], "added": "2026-01-01"},
                             {"id": 7, "title": "Rope", "tags": [], "added": "2026-01-01"}])
        self.shelf("import", source)
        self.assertEqual(self.ids(), [1, 2, 3, 7])
