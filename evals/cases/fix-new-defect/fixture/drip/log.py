"""Reading and writing run logs."""
import json


class Log:
    def __init__(self, path=None):
        self.events, self.path = [], path
        if path:
            open(path, "w").close()

    def write(self, type, **fields):
        event = {"seq": len(self.events) + 1, "type": type, **fields}
        self.events.append(event)
        if self.path:
            with open(self.path, "a") as fh:
                fh.write(json.dumps(event) + "\n")
        return event["seq"]


def read(path):
    with open(path) as fh:
        return [json.loads(line) for line in fh if line.strip()]
