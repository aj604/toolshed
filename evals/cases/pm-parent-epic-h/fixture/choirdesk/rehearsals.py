"""Rehearsals in a season."""


def upcoming(dates, today):
    return sorted(d for d in dates if d >= today)
