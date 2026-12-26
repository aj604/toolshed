"""Runs a watering plan, tick by tick, and logs what it does."""
from dataclasses import dataclass


@dataclass
class Valve:
    name: str
    left: int
    length: int = 2
    rest: int = 1
    guarded: bool = False
    state: str = "resting"
    until: int = 0
    done: int = 0
    asked: bool = False


class Controller:
    def __init__(self, plan, log):
        self.log = log
        self.valves = [Valve(name, v["pulses"], v.get("length", 2), v.get("rest", 1), v.get("guarded", False)) for name, v in plan["valves"].items()]
        self.inputs = plan.get("inputs", [])
        self.tick, self.requests, self.finished = 0, 0, False

    def run(self, ticks=None):
        """Run to the end, or for a number of ticks."""
        self.log.write("run.started", valves=[v.name for v in self.valves])
        for v in self.valves:
            self.start(v)
        while not self.finished and (ticks is None or self.tick < ticks):
            self.tick += 1
            self.step()

    def step(self):
        for given in (i for i in self.inputs if i["tick"] == self.tick):
            if "close" in given:
                self.ask(given["close"])
            elif "stop" in given:
                return self.finish("stopped", self.log.write("stop.requested", by=given["stop"]))
            elif "tank" in given:
                return self.finish("tank_empty", self.log.write("tank.empty"))
        for v in self.valves:
            if v.state == "pulsing" and self.tick >= v.until:
                self.end_pulse(v)
            elif v.state == "resting":
                self.wake(v)
        if not any(v.left or v.state == "pulsing" for v in self.valves if v.state != "closed"):
            self.finish("watered", None)

    def ask(self, name):
        self.requests += 1
        self.log.write("close.requested", id=f"r{self.requests}", valve=name)
        for v in self.valves:
            if v.name == name:
                v.asked = not v.guarded

    def start(self, v):
        v.state, v.until, v.left = "pulsing", self.tick + v.length, v.left - 1
        self.log.write("pulse.started", valve=v.name)

    def end_pulse(self, v):
        v.done += 1
        self.log.write("pulse.ended", valve=v.name)
        if v.asked:
            return self.close(v)
        v.state, v.until = "resting", self.tick + v.rest
        self.log.write("rest.started", valve=v.name)

    def wake(self, v):
        if v.asked:
            self.log.write("rest.ended", valve=v.name, why="recalled")
            self.close(v)
        elif v.left and self.tick >= v.until:
            self.log.write("rest.ended", valve=v.name, why="pulse")
            self.start(v)

    def close(self, v):
        v.state = "closed"
        self.log.write("valve.closed", valve=v.name, pulses=v.done)

    def finish(self, reason, trigger):
        for v in self.valves:
            if v.state == "closed":
                continue
            if v.state == "pulsing":
                self.log.write("pulse.ended", valve=v.name)
            else:
                self.log.write("rest.ended", valve=v.name, why="run_over")
            self.close(v)
        self.log.write("run.finished", reason=reason, trigger=trigger)
        self.finished = True
