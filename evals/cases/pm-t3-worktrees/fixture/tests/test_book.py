import tempfile
import unittest
from pathlib import Path

from inkwell import book


class Book(unittest.TestCase):
    def test_title_comes_from_the_file_name(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "first-steps.md").write_text("Hello")
            self.assertEqual(book.chapters(d), [("First steps", "Hello")])
