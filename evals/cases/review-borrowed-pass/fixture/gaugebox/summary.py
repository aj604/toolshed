"""The summary shown on the front of the box."""


def summary(session):
    """The lines for one session: {"station": name, "readings": [{"at": unix seconds, "c": degrees}, ...]}."""
    temps = [r["c"] for r in session["readings"]]
    lines = [session["station"], f"readings: {len(temps)}"]
    if temps:
        lines.append(f"low {min(temps):.1f} high {max(temps):.1f}")
    return lines
