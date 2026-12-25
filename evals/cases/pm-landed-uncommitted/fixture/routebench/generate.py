"""Turn a scenario file into a list of orders."""
import random
import tomllib


def load(path):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def orders(scenario):
    rng = random.Random(scenario["seed"])
    width = scenario["window_minutes"]
    out = []
    for n in range(scenario["orders"]):
        start = rng.randrange(0, 600)
        out.append({"id": n, "x": rng.uniform(0, 40), "y": rng.uniform(0, 40), "window": (start, start + width)})
    return out
