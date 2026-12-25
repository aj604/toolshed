import contextlib
import io
import os
import tempfile
import unittest

from drip.cli import main
from drip.controller import Controller
from drip.log import Log
from drip.requests import outcomes


def run(plan, ticks=None):
    log = Log()
    Controller(plan, log).run(ticks)
    return log.events


class RequestsTest(unittest.TestCase):
    def test_a_request_is_followed_to_the_close(self):
        events = run({"valves": {"V1": {"pulses": 6}, "V2": {"pulses": 6}}, "inputs": [{"tick": 1, "close": "V2"}]})
        close = next(e["seq"] for e in events if e["type"] == "valve.closed" and e["valve"] == "V2")
        self.assertEqual(outcomes(events), [("r1", "V2", f"closed at {close}")])

    def test_a_request_is_pending_until_the_valve_closes(self):
        events = run({"valves": {"V1": {"pulses": 6, "length": 4}}, "inputs": [{"tick": 1, "close": "V1"}]}, ticks=2)
        self.assertEqual(outcomes(events), [("r1", "V1", "pending")])

    def test_command(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        path = os.path.join(d.name, "run.jsonl")
        Controller({"valves": {"V1": {"pulses": 6}}, "inputs": [{"tick": 1, "close": "V1"}]}, Log(path)).run(ticks=1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["requests", path]), 0)
        self.assertEqual(out.getvalue(), "r1 V1: pending\n")
