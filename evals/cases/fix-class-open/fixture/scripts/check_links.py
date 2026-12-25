"""Every relative link and #heading in the Markdown files must resolve."""
import re
import sys
from pathlib import Path

root, bad = Path(__file__).resolve().parent.parent, []
slug = lambda h: re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-")
for md in [root / "README.md", *root.glob("docs/*.md")]:
    for link in re.findall(r"\]\(([^)]+)\)", md.read_text()):
        if "://" in link:
            continue
        path, _, frag = link.partition("#")
        target = (md.parent / path) if path else md
        if not target.exists():
            bad.append(f"{md.name}: {link}")
        elif frag and frag not in [slug(h) for h in re.findall(r"^#+ (.+)$", target.read_text(), re.M)]:
            bad.append(f"{md.name}: {link} (no such heading)")
print("\n".join(bad) or "links ok")
sys.exit(bool(bad))
