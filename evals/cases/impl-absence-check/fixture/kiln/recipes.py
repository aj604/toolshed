"""Recipe files."""
import json
import os
import re

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]*")


class Refused(Exception):
    """Something the person asked for that can't be done. The message is for them."""


def path_of(folder, name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise Refused(f"not a recipe name: {name}")
    return os.path.join(folder, f"{name}.json")


def names(folder):
    return [n[:-5] for n in sorted(os.listdir(folder)) if n.endswith(".json")]


def load(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise Refused(f"no recipe {os.path.basename(path)[:-5]}") from None


def save(path, recipe):
    """Replace the file in one step, so the panel never reads half a recipe."""
    with open(f"{path}.tmp", "w") as fh:
        json.dump(recipe, fh, indent=2)
        fh.write("\n")
    os.replace(f"{path}.tmp", path)
