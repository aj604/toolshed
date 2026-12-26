"""Runs waiting jobs, oldest first."""
from pressroom.errors import BadFile, PrinterError


class Worker:
    def __init__(self, store, send):
        self.store, self.send = store, send

    def next_job(self):
        return next((j for j in self.store.jobs if j["state"] == "waiting"), None)

    def step(self):
        """Run one job. Returns it, or None when nothing is waiting."""
        job = self.next_job()
        if job is None:
            return None
        try:
            self.send(job)
        except (PrinterError, BadFile) as e:
            job.update(state="failed", error=str(e))
        else:
            job.update(state="done", error=None)
        self.store.save()
        return job
