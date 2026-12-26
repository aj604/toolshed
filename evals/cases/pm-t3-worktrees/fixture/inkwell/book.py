"""Collect notes into chapters."""
from pathlib import Path


def chapters(folder):
    return [(p.stem.replace("-", " ").capitalize(), p.read_text()) for p in sorted(Path(folder).glob("*.md"))]
