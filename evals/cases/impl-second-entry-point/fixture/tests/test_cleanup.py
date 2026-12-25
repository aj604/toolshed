from tests.support import ShelfCase


class CleanupTest(ShelfCase):
    def test_tidy_keeps_newer_items(self):
        self.shelf("tidy", "--before", "2024-01-01")
        self.assertEqual(self.ids(), [1, 2, 3])

    def test_dedupe_keeps_distinct_titles(self):
        self.shelf("dedupe")
        self.assertEqual(self.ids(), [1, 2, 3])

    def test_limit_is_kept(self):
        self.shelf("limit", "5")
        self.shelf("add", "Rope")
        self.assertEqual(self.shelf("limit")[1], "5\n")
        self.assertEqual(self.ids(), [1, 2, 3, 4])

    def test_stats(self):
        self.assertEqual(self.shelf("stats")[1], "tools     2\nuntagged  1\n")
