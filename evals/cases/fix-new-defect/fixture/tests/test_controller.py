import unittest

from drip.controller import Controller
from drip.log import Log


def run(plan, ticks=None):
    log = Log()
    Controller(plan, log).run(ticks)
    return log.events


class ControllerTest(unittest.TestCase):
    def test_every_pulse_is_given(self):
        events = run({"valves": {"V1": {"pulses": 3}, "V2": {"pulses": 1}}})
        closed = {e["valve"]: e["pulses"] for e in events if e["type"] == "valve.closed"}
        self.assertEqual(closed, {"V1": 3, "V2": 1})
        self.assertEqual((events[-1]["type"], events[-1]["reason"]), ("run.finished", "watered"))

    def test_a_stop_cuts_the_pulse(self):
        events = run({"valves": {"V1": {"pulses": 3}}, "inputs": [{"tick": 1, "stop": "sam"}]})
        self.assertEqual([e["type"] for e in events[-4:]], ["stop.requested", "pulse.ended", "valve.closed", "run.finished"])
        self.assertEqual(events[-1]["reason"], "stopped")
