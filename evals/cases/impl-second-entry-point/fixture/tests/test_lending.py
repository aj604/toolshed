from tests.support import ShelfCase


class LendingTest(ShelfCase):
    def test_lend_and_back(self):
        self.shelf("lend", "1", "Ana")
        self.assertEqual(self.shelf("lent")[1], "Ana  Drill\n")
        self.assertEqual(self.shelf("back", "1")[0], 0)
        self.assertEqual(self.shelf("back", "1")[0], 2)

    def test_an_item_is_lent_once(self):
        self.shelf("lend", "1", "Ana")
        self.assertEqual(self.shelf("lend", "1", "Bo")[0], 2)
