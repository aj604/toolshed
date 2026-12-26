"""Runs waiting jobs, oldest first, and retries the ones a printer refused."""
import time

from pressroom.errors import BadFile, PrinterError

MAX_ATTEMPTS = 4
FIRST_DELAY = 30


class Worker:
    def __init__(self, store, send, clock=time.time):
        self.store, self.send, self.clock = store, send, clock

    def next_job(self):
        now = self.clock()
        return next((j for j in self.store.jobs if j["state"] == "waiting" and j["not_before"] <= now), None)

    def step(self):
        """Run one job. Returns it, or None when nothing is due."""
        job = self.next_job()
        if job is None:
            return None
        job["attempts"] += 1
        try:
            self.send(job)
        except BadFile as e:
            job.update(state="failed", error=str(e))
        except PrinterError as e:
            job["error"] = str(e)
            if job["attempts"] >= MAX_ATTEMPTS:
                job["state"] = "failed"
            else:
                job["not_before"] = self.clock() + FIRST_DELAY * 2 ** job["attempts"]
        else:
            job.update(state="done", error=None)
        self.store.save()
        return job
