"""The job list, kept in one JSON file."""
import json
from pathlib import Path


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.jobs = json.loads(self.path.read_text()) if self.path.exists() else []

    def save(self):
        self.path.write_text(json.dumps(self.jobs, indent=1) + "\n")

    def add(self, name, printer):
        job = {"id": len(self.jobs) + 1, "name": name, "printer": printer, "state": "waiting", "error": None}
        self.jobs.append(job)
        self.save()
        return job

    def get(self, job_id):
        return next((j for j in self.jobs if j["id"] == job_id), None)
