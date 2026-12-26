import contextlib
import io
import tempfile
import time
import unittest
from pathlib import Path

from pressroom.cli import main
from pressroom.errors import BadFile, PrinterError
from pressroom.store import Store
from pressroom.worker import Worker


class WorkerTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store = Store(Path(d.name) / "jobs.json")
        self.sent = []
        self.now = 1000

    def worker(self, *errors):
        """A worker whose first sends raise `errors` in turn, and then succeed."""
        errors = list(errors)

        def send(job):
            self.sent.append(job["name"])
            if errors:
                raise errors.pop(0)
        return Worker(self.store, send, clock=lambda: self.now)

    def cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main([*argv, "--db", str(self.store.path)])
        return code, out.getvalue()

    def test_runs_oldest_first(self):
        self.store.add("a.pdf", "front")
        self.store.add("b.pdf", "front")
        w = self.worker()
        while w.step():
            pass
        self.assertEqual(self.sent, ["a.pdf", "b.pdf"])
        self.assertEqual({j["state"] for j in self.store.jobs}, {"done"})

    def test_bad_file_fails(self):
        self.store.add("a.pdf", "front")
        job = self.worker(BadFile("damaged")).step()
        self.assertEqual((job["state"], job["error"], job["attempts"]), ("failed", "damaged", 1))

    def test_printer_error_is_retried(self):
        self.store.add("a.pdf", "front")
        w = self.worker(PrinterError("off"))
        job = w.step()
        self.assertEqual((job["state"], job["error"], job["attempts"]), ("waiting", "off", 1))
        self.assertGreater(job["not_before"], self.now)
        self.assertIsNone(w.step())
        self.now = job["not_before"]
        self.assertEqual(w.step()["state"], "done")

    def test_delay_grows(self):
        self.store.add("a.pdf", "front")
        w = self.worker(*[PrinterError("off")] * 3)
        delays = []
        for _ in range(3):
            job = w.step()
            delays.append(job["not_before"] - self.now)
            self.now = job["not_before"]
        self.assertEqual(delays, sorted(set(delays)))

    def test_gives_up_after_four_attempts(self):
        self.store.add("a.pdf", "front")
        w = self.worker(*[PrinterError("off")] * 9)
        for _ in range(4):
            job = w.step()
            self.now += 10_000
        self.assertEqual((job["state"], job["attempts"]), ("failed", 4))
        self.assertIsNone(w.step())

    def test_a_retry_does_not_hold_up_the_queue(self):
        self.store.add("a.pdf", "front")
        self.store.add("b.pdf", "back")
        w = self.worker(PrinterError("off"))
        w.step()
        self.assertEqual(w.step()["name"], "b.pdf")

    def test_jobs_shows_attempts_and_next_time(self):
        self.store.add("a.pdf", "front")
        self.store.add("b.pdf", "back")
        job = self.worker(PrinterError("off")).step()
        _, out = self.cli("jobs")
        first, second = out.splitlines()
        self.assertIn("attempts=1", first)
        self.assertIn(time.strftime("next=%H:%M:%S", time.localtime(job["not_before"])), first)
        self.assertIn("attempts=0", second)
        self.assertNotIn("next=", second)

    def test_rerun_starts_again_from_zero(self):
        self.store.add("a.pdf", "front")
        self.worker(BadFile("damaged")).step()
        self.assertEqual(self.cli("rerun", "1")[0], 0)
        job = Store(self.store.path).get(1)
        self.assertEqual((job["state"], job["attempts"], job["not_before"]), ("waiting", 0, 0))
        self.assertEqual(self.cli("rerun", "1")[0], 2)
