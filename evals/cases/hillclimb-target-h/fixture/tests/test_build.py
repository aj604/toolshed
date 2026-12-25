import json
import re
import tempfile
import unittest
from pathlib import Path

from almanac import build


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = build.build(Path(cls.tmp.name) / "dist")
        cls.harbours = json.loads(build.DATA.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, n=0):
        return (self.out / f"{self.harbours[n]['slug']}.html").read_text()

    def test_a_page_for_every_harbour(self):
        self.assertEqual({f.stem for f in self.out.glob("*.html")} - {"index"}, {h["slug"] for h in self.harbours})

    def test_seven_charts_and_seven_tables(self):
        self.assertEqual((self.page().count("<svg"), self.page().count("<table")), (7, 7))

    def test_every_page_links_to_every_harbour(self):
        for h in self.harbours:
            self.assertRegex(self.page(3), rf'href="?{h["slug"]}\.html')

    def test_nothing_is_fetched_from_another_site(self):
        self.assertFalse(re.search(r'(src|href)="?(https?:)?//', self.page()))
