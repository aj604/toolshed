import tempfile
import unittest
from pathlib import Path

from pressroom.errors import BadFile, PrinterError
from pressroom.store import Store
from pressroom.worker import Worker


class WorkerTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store = Store(Path(d.name) / "jobs.json")
        self.sent = []

    def test_runs_oldest_first(self):
        self.store.add("a.pdf", "front")
        self.store.add("b.pdf", "front")
        w = Worker(self.store, lambda j: self.sent.append(j["name"]))
        while w.step():
            pass
        self.assertEqual(self.sent, ["a.pdf", "b.pdf"])
        self.assertEqual({j["state"] for j in self.store.jobs}, {"done"})

    def test_bad_file_fails(self):
        self.store.add("a.pdf", "front")

        def send(job):
            raise BadFile("damaged")
        job = Worker(self.store, send).step()
        self.assertEqual((job["state"], job["error"]), ("failed", "damaged"))
