import json
from datetime import date
from pathlib import Path


def load(path="data/shifts.json"):
    """`[(name, date, hours)]` from the shift file."""
    return [(s["name"], date.fromisoformat(s["day"]), s["hours"]) for s in json.loads(Path(path).read_text())]
