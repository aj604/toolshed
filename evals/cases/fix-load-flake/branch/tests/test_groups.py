import unittest

from beacon.groups import Group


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
