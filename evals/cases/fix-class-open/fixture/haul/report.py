"""What a run did, one JSON file per run."""
import json
import time
from pathlib import Path


def write(state, results, keep):
    folder = Path(state) / "reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"{time.time_ns()}.json"
    path.write_text(json.dumps({"jobs": results}, indent=2) + "\n")
    for old in sorted(folder.glob("*.json"))[:-keep]:
        old.unlink()
    return path
