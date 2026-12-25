"""Comparing a finished copy with its source."""
import hashlib


class Mismatch(Exception):
    pass


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def same(source, copy):
    if digest(source) != digest(copy):
        raise Mismatch(f"{copy} differs from {source}")
