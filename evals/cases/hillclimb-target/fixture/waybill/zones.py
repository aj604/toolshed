"""Which price zone a postcode is in."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data/zones.csv"


class Zones:
    def __init__(self, path=DATA):
        self.rows = []
        with open(path) as fh:
            for row in csv.DictReader(fh):
                if any(r["postcode"] == row["postcode"] for r in self.rows):
                    raise ValueError(f"postcode {row['postcode']} is listed twice")
                self.rows.append(row)

    def lookup(self, postcode):
        for row in self.rows:
            if row["postcode"] == postcode:
                return int(row["zone"])
        raise KeyError(postcode)
