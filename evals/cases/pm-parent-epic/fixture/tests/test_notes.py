import unittest

from fieldnotes import notes


class Notes(unittest.TestCase):
    def test_keeps_its_site(self):
        self.assertEqual(notes.note("north", "wet", 5)["site"], "north")
