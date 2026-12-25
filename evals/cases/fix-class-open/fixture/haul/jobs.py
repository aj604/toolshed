"""The queue: an append-only file of job events, folded into the current state of each job."""
import json
from pathlib import Path


class Queue:
    def __init__(self, state):
        self.path = Path(state) / "queue.jsonl"
        self.jobs = {}
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                self.fold(json.loads(line))
        for job in self.jobs.values():
            if job["status"] == "running":          # the last run died here
                self.write(job["id"], status="waiting")

    def fold(self, event):
        self.jobs.setdefault(event["id"], {}).update(event)

    def write(self, id, **changes):
        event = {"id": id, **changes}
        with open(self.path, "a") as fh:
            fh.write(json.dumps(event) + "\n")
        self.fold(event)

    def add(self, source, target):
        id = len(self.jobs) + 1
        self.write(id, source=str(source), target=str(target), status="waiting", attempts=0)
        return id

    def waiting(self):
        return [j for j in self.jobs.values() if j["status"] == "waiting"]
