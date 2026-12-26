"""The loans file."""
import json
import os


def load(path):
    """Return the loans in the file, or none if it doesn't exist yet."""
    if not os.path.exists(path):
        return []
    with open(path) as fh:
        return json.load(fh)["loans"]


def save(path, loans):
    """Write the loans back, sorted by due date."""
    loans = sorted(loans, key=lambda x: (x["due"], x["member"], x["isbn"]))
    with open(path, "w") as fh:
        json.dump({"loans": loans}, fh, indent=2)
        fh.write("\n")
