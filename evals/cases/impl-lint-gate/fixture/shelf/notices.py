"""The letters sent for late loans."""
from shelf import overdue

SUBJECT = "A book is due back"


def text(name, loan, today):
    """The letter for one late loan."""
    days = overdue.days_late(loan, today)
    fee = overdue.fee_cents(loan, today) / 100
    unit = "day" if days == 1 else "days"
    return f"Dear {name},\n\n{loan['isbn']} is {days} {unit} late. The fee so far is {fee:.2f}.\n"


def for_loans(loans, members, today):
    """One (email, subject, text) per late loan of a known member."""
    out = []
    for loan in loans:
        who = members.get(loan["member"])
        if who and overdue.days_late(loan, today):
            out.append((who["email"], SUBJECT, text(who["name"], loan, today)))
    return out
