import datetime
import unittest

from shelf import notices

TODAY = datetime.date(2031, 4, 10)
ANN = {"m1": {"name": "Ann", "email": "ann@example.com"}}


class NoticesTest(unittest.TestCase):
    def test_only_late_loans_of_known_members(self):
        loans = [
            {"member": "m1", "isbn": "9780306406157", "due": "2031-04-09"},
            {"member": "m1", "isbn": "9780131103627", "due": "2031-04-10"},
            {"member": "m2", "isbn": "9780131103627", "due": "2031-01-01"},
        ]
        letters = notices.for_loans(loans, ANN, TODAY)
        self.assertEqual([x[0] for x in letters], ["ann@example.com"])
        self.assertIn("9780306406157 is 1 day late. The fee so far is 0.20.", letters[0][2])
