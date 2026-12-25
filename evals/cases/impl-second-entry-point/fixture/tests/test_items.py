from tests.support import ShelfCase


class ItemsTest(ShelfCase):
    def test_add_prints_the_new_id(self):
        self.assertEqual(self.shelf("add", "Rope"), (0, "4\n"))

    def test_list_by_tag(self):
        self.assertEqual(self.shelf("list", "--tag", "tools")[1], "1 Drill [tools]\n3 Saw [tools]\n")

    def test_rm(self):
        self.assertEqual(self.shelf("rm", "2")[0], 0)
        self.assertEqual(self.ids(), [1, 3])

    def test_rm_unknown(self):
        self.assertEqual(self.shelf("rm", "9")[0], 2)
        self.assertEqual(self.ids(), [1, 2, 3])
