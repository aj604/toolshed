import json
import os
import tempfile
import unittest
from pathlib import Path

from haul import config, runner
from haul.jobs import Queue
from haul.lock import Busy, RunLock


class RunTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.state = self.dir / "state"
        self.state.mkdir()
        (self.dir / "a").write_bytes(os.urandom(5000))
        self.naps = []

    def run_all(self, **settings):
        (self.state / "haul.json").write_text(json.dumps(settings))
        return runner.run(self.state, Queue(self.state), config.load(self.state), self.naps.append)

    def test_a_copy_reaches_its_target_and_leaves_no_spool_file(self):
        Queue(self.state).add(self.dir / "a", self.dir / "b")
        self.assertEqual(self.run_all()[0]["status"], "done")
        self.assertEqual((self.dir / "a").read_bytes(), (self.dir / "b").read_bytes())
        self.assertEqual(list((self.state / "spool").iterdir()), [])

    def test_a_missing_source_is_retried_with_growing_waits(self):
        Queue(self.state).add(self.dir / "gone", self.dir / "b")
        self.assertEqual(self.run_all(attempts=3)[0]["attempts"], 3)
        self.assertEqual(len(self.naps), 2)

    def test_a_partial_copy_is_resumed(self):
        id = Queue(self.state).add(self.dir / "a", self.dir / "b")
        (self.state / "spool").mkdir()
        (self.state / "spool" / f"{id}.part").write_bytes((self.dir / "a").read_bytes()[:3000])
        self.run_all(limit_kbps=1)
        self.assertAlmostEqual(sum(self.naps), 2000 / 1024, places=3)

    def test_a_job_left_running_is_picked_up(self):
        q = Queue(self.state)
        q.write(q.add(self.dir / "a", self.dir / "b"), status="running")
        self.assertEqual(self.run_all()[0]["status"], "done")

    def test_a_second_run_is_refused(self):
        with RunLock(self.state), self.assertRaises(Busy):
            self.run_all()

    def test_a_bad_copy_is_a_mismatch(self):
        id = Queue(self.state).add(self.dir / "a", self.dir / "b")
        (self.state / "spool").mkdir()
        (self.state / "spool" / f"{id}.part").write_bytes(b"x" * 9000)
        self.assertEqual(self.run_all(attempts=1)[0]["status"], "mismatch")
