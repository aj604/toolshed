"""python3 -m almanac.build OUT: write the almanac into OUT."""
import json
import shutil
import sys
from pathlib import Path

from almanac import page

DATA = Path(__file__).resolve().parent.parent / "data/harbours.json"


def build(out):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    harbours = json.loads(DATA.read_text())
    for h in harbours:
        (out / f"{h['slug']}.html").write_text(page.render(h, harbours))
    return out


if __name__ == "__main__":
    build(sys.argv[1])
