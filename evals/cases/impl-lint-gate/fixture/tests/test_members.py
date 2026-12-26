import unittest

from shelf import members


class MembersTest(unittest.TestCase):
    def test_add(self):
        known = {}
        members.add(known, "m1", "Ann", "ann@example.com")
        self.assertEqual(known, {"m1": {"name": "Ann", "email": "ann@example.com"}})

    def test_add_refuses(self):
        for member, email in (("m1", "b@example.com"), ("m2", "nowhere")):
            with self.subTest(member=member), self.assertRaises(ValueError):
                members.add({"m1": {}}, member, "Bo", email)

    def test_rename(self):
        known = {"m1": {"name": "Ann"}}
        members.rename(known, "m1", "m9")
        self.assertEqual(known, {"m9": {"name": "Ann"}})
