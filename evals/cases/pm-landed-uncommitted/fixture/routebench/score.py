"""Grade a planner's routes."""


def late_minutes(stops):
    return sum(max(0, s["arrived"] - s["window"][1]) for s in stops)
