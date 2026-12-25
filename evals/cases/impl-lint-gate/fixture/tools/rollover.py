"""Yearly rollover: moves every loan due in the closing year into an archive file."""
import json
import sys
from pathlib import Path


def main(store, year):
    path = Path(store)
    loans = json.loads(path.read_text())["loans"]
    old = [x for x in loans if x["due"].startswith(year)]
    path.with_name(f"loans-{year}.json").write_text(json.dumps({"loans": old}, indent=2) + "\n")
    path.write_text(json.dumps({"loans": [x for x in loans if x not in old]}, indent=2) + "\n")
    print(f"archived {len(old)} loans")


main(*sys.argv[1:])
