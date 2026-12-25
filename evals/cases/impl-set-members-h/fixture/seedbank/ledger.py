"""The ledger file: one record a line, `kind id field=value ...`. Comments and blank lines are kept."""
import shlex


def split(line):
    words = shlex.split(line, comments=True)
    return (words[0], words[1], dict(w.split("=", 1) for w in words[2:])) if words else None


def join(kind, rid, fields):
    return " ".join([kind, rid, *(f"{f}={shlex.quote(v)}" for f, v in fields.items())])


def load(path):
    """[(line number, kind, id, fields)], with every value still text."""
    with open(path) as fh:
        return [(n, *row) for n, line in enumerate(fh, 1) if (row := split(line))]


def replace(path, number, line):
    """Rewrite one line and leave the others exactly as they were."""
    with open(path) as fh:
        lines = fh.read().splitlines()
    lines[number - 1] = line
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
