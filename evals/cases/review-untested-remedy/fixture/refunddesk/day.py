"""One day's folder: the event log and the open refunds."""
import json
from pathlib import Path


class Day:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.log, self.state = self.folder / "events.jsonl", self.folder / "desk.json"

    def events(self):
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []

    def append(self, at, type, **data):
        event = {"seq": len(self.events()), "at": at, "type": type, **data}
        with self.log.open("a") as fh:
            fh.write(json.dumps(event) + "\n")
        return event

    def desk(self):
        return json.loads(self.state.read_text()) if self.state.exists() else {"next": 1, "queue": [], "parked": []}

    def save(self, desk):
        self.state.write_text(json.dumps(desk, indent=1) + "\n")
