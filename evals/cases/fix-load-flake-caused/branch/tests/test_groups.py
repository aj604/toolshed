import unittest

from beacon.groups import LIMIT, Group, GroupFull


class GroupTest(unittest.TestCase):
    def test_join(self):
        group = Group("hall")
        device = group.join("hall-lamp")
        self.assertEqual(device.name, "hall-lamp")
        self.assertIn("hall-lamp", group.members)

    def test_leave(self):
        group = Group("porch")
        group.join("porch-lamp")
        group.leave("porch-lamp")
        self.assertEqual(group.members, {})

    def test_a_group_is_full_at_its_limit(self):
        group = Group("warehouse")
        for n in range(LIMIT):
            group.join(f"shelf-{n}")
        with self.assertRaises(GroupFull):
            group.join("one-too-many")
