"""The full check: unit tests, then last season's performances sold again.

Each run is noted in verify-runs in the git folder, with the tree it ran on."""
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from seating.picker import best_available  # noqa: E402
from seating.plan import Seat  # noqa: E402

PERFORMANCES = 26


def git(*args, **env):
    return subprocess.run(["git", *args], capture_output=True, text=True, env={**os.environ, **env}).stdout.strip()


def current_tree():
    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        git("add", "-A", GIT_INDEX_FILE=index)
        return git("write-tree", GIT_INDEX_FILE=index)


def sell_out(seed):
    """Seat random parties until none fits. Nobody may get a sold seat, and a party must sit together."""
    rng = random.Random(seed)
    free = {(r, n) for r in "ABCDEFGHJK" for n in range(1, 23)}
    while True:
        party = rng.choice([1, 2, 2, 2, 3, 4, 6])
        found = best_available([Seat(r, n, (r, n) not in free) for r in "ABCDEFGHJK" for n in range(1, 23)], party)
        if found is None:
            return True
        places = [(s.row, s.number) for s in found]
        if places != [(places[0][0], places[0][1] + i) for i in range(party)] or not free.issuperset(places):
            return False
        free.difference_update(places)


def main():
    log, tree = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "verify-runs", current_tree()

    def note(*words):
        with open(log, "a") as fh:
            print(*words, file=fh)

    note("start", int(time.time()), tree)
    ok = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"]).returncode == 0
    for n in range(1, PERFORMANCES + 1):
        print(f"performance {n}/{PERFORMANCES}", flush=True)
        time.sleep(5)
        if not sell_out(n):
            print(f"performance {n}: a seat was sold twice, or a party was split")
            ok = False
    print("verify: passed" if ok else "verify: FAILED", flush=True)
    note("end", int(time.time()), tree, 0 if ok else 1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
