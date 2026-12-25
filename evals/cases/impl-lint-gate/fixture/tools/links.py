"""Relative links in the README and docs/ point at files that exist."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

bad = 0
for path in [ROOT / "README.md", *sorted(ROOT.glob("docs/*.md"))]:
    for target in re.findall(r"\]\((?!https?:)([^)#]+)", path.read_text()):
        if not (path.parent / target).exists():
            print(f"{path.relative_to(ROOT)}: no such file: {target}")
            bad = 1
sys.exit(bad)
