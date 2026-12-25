import datetime
import unittest

from shelf import overdue

TODAY = datetime.date(2031, 4, 10)


def loan(member, due):
    return {"member": member, "isbn": "9780306406157", "due": due}


class OverdueTest(unittest.TestCase):
    def test_fee_grows_and_stops(self):
        dues = ("2031-04-11", "2031-04-08", "2030-01-01")
        fees = [overdue.fee_cents(loan("m1", due), TODAY) for due in dues]
        self.assertEqual(fees, [0, 40, 1000])

    def test_report_lists_the_latest_first(self):
        loans = [loan("m1", "2031-04-09"), loan("m2", "2031-04-01")]
        self.assertEqual(
            overdue.report(loans, TODAY),
            ["m2  9780306406157  9 days  1.80", "m1  9780306406157  1 days  0.20"],
        )
