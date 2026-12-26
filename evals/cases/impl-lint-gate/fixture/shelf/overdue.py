"""Late loans and what they cost."""
import datetime

FEE_CENTS_PER_DAY = 20
MAX_FEE_CENTS = 1000


def days_late(loan, today):
    """How many days past its due date a loan is, never below zero."""
    due = datetime.date.fromisoformat(loan["due"])
    return max((today - due).days, 0)


def fee_cents(loan, today):
    """What a late loan costs so far."""
    return min(days_late(loan, today) * FEE_CENTS_PER_DAY, MAX_FEE_CENTS)


def report(loans, today):
    """One line per late loan, the latest first."""
    late = [x for x in loans if days_late(x, today)]
    late.sort(key=lambda x: (x["due"], x["member"]))
    return [
        f"{x['member']}  {x['isbn']}  {days_late(x, today)} days  {fee_cents(x, today) / 100:.2f}"
        for x in late
    ]
