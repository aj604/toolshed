"""Partly copied files. A copy goes to the spool first and moves to its target once it is whole."""
from pathlib import Path


class Spool:
    def __init__(self, state):
        self.dir = Path(state) / "spool"
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, job):
        return self.dir / f"{job['id']}.part"

    def have(self, job):
        """Bytes already copied by an earlier attempt."""
        p = self.path(job)
        return p.stat().st_size if p.exists() else 0

    def discard(self, job):
        self.path(job).unlink(missing_ok=True)
