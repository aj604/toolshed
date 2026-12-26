"""Choosing seats for a party."""


def best_available(seats, party):
    """The first `party` free seats next to each other, front row first and low numbers first, or None."""
    run = []
    for seat in sorted(seats):
        if seat.taken:
            run = []
            continue
        if run and (seat.row, seat.number) != (run[-1].row, run[-1].number + 1):
            run = []
        run.append(seat)
        if len(run) == party:
            return run
    return None
