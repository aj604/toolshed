import os

from shelf.store import read_items
from tests.support import ShelfCase


class SheetTest(ShelfCase):
    def test_edited_titles_and_new_lines(self):
        path = os.path.join(self.folder, "sheet.txt")
        self.shelf("sheet", path)
        with open(path) as fh:
            text = fh.read()
        with open(path, "w") as fh:
            fh.write(text.replace("Paint", "White paint") + " | Rope | camp\n")
        self.assertEqual(self.shelf("apply", path)[0], 0)
        self.assertEqual([i["title"] for i in read_items(self.path)], ["Drill", "White paint", "Saw", "Rope"])

    def test_a_broken_line_changes_nothing(self):
        path = os.path.join(self.folder, "sheet.txt")
        with open(path, "w") as fh:
            fh.write("1 | Drill\n")
        self.assertEqual(self.shelf("apply", path)[0], 2)
        self.assertEqual(self.ids(), [1, 2, 3])
