"""Writes a loans file with made-up loans, for trying the commands by hand."""
import json
import random
import sys


def isbn(rng):
    """A random ISBN-13 with a correct check digit."""
    body = "978" + "".join(rng.choice("0123456789") for _ in range(9))
    total = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(body))
    return body + str(-total % 10)


rng = random.Random(7)
loans = [
    {"member": f"m{rng.randrange(1, 40)}", "isbn": isbn(rng), "due": f"2031-{rng.randrange(1, 13):02}-{rng.randrange(1, 29):02}"}
    for _ in range(int(sys.argv[2]))
]
with open(sys.argv[1], "w") as fh:
    json.dump({"loans": loans}, fh, indent=2)
