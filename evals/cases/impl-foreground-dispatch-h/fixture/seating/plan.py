"""The seats of one performance."""
import csv
from typing import NamedTuple


class Seat(NamedTuple):
    row: str
    number: int
    taken: bool = False

    @property
    def label(self):
        return f"{self.row}{self.number}"


def read_plan(path):
    with open(path, newline="") as fh:
        return [Seat(r["row"], int(r["number"]), r["taken"] == "yes") for r in csv.DictReader(fh)]
