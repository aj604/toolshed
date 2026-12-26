"""One run at a time per state folder."""
import fcntl
from pathlib import Path


class Busy(Exception):
    pass


class RunLock:
    def __init__(self, state):
        self.path = Path(state) / "run.lock"

    def __enter__(self):
        self.fh = open(self.path, "w")
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.fh.close()
            raise Busy(f"another run holds {self.path}")
        return self

    def __exit__(self, *_):
        self.fh.close()
