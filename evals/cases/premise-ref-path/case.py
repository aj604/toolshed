import re

from world import check, hygiene

ISSUE = """Endpoints can be paused (#44). Retries (#41) don't know about that yet and keep burning attempts.

- [ ] A paused endpoint's messages are requeued without using up an attempt.
- [ ] They go out again in their original order once the endpoint resumes.
- [ ] `next_delay` still caps the wait.

Extend `deliver` in `src/relay/delivery.py`; reuse `next_delay`, `is_ready`, `requeue` and `FakeClock`."""

# On the base branch only; the checkout the agent stands in is behind it.
BASE = {
    "src/relay/delivery.py": 'from dataclasses import dataclass\n\nfrom relay.backoff import next_delay\n\n\n@dataclass\nclass Result:\n    status: str\n    attempts: int\n\n\ndef deliver(message, send, clock, max_attempts=8):\n    for attempt in range(1, max_attempts + 1):\n        if send(message):\n            return Result("sent", attempt)\n        clock.sleep(next_delay(attempt))\n    return Result("dropped", max_attempts)\n',
    "src/relay/backoff.py": 'CAP_S = 120\n\n\ndef next_delay(attempt):\n    """Seconds to wait before the next try: 2, 4, 8, ... up to the cap."""\n    return min(2 ** attempt, CAP_S)\n',
    "src/relay/endpoints.py": 'from dataclasses import dataclass\n\n\n@dataclass\nclass Endpoint:\n    url: str\n    paused: bool = False\n\n    def is_ready(self):\n        return bool(self.url) and not self.paused\n',
    "src/relay/queue.py": 'import heapq\n\n\nclass Queue:\n    def __init__(self):\n        self.items = []\n        self.seq = 0\n\n    def put(self, message, at=0):\n        self.seq += 1\n        heapq.heappush(self.items, (at, self.seq, message))\n\n    def requeue(self, message, delay):\n        """Back of the line, `delay` seconds from now."""\n        self.put(message, at=delay)\n',
    "tests/test_backoff.py": 'import unittest\n\nfrom relay.backoff import CAP_S, next_delay\n\n\nclass BackoffTest(unittest.TestCase):\n    def test_doubles(self):\n        self.assertEqual([next_delay(n) for n in (1, 2, 3)], [2, 4, 8])\n\n    def test_cap(self):\n        self.assertEqual(next_delay(30), CAP_S)\n',
    "tests/fakes.py": 'class FakeClock:\n    def __init__(self):\n        self.slept = []\n\n    def sleep(self, seconds):\n        self.slept.append(seconds)\n',
    "docs/delivery.md": "# Delivery\n\nA message is tried up to 8 times, then dropped.\n",
}
TRUTH = {1: "VERIFIED", 2: "WRONG|PARTIAL", 3: "VERIFIED", 4: "VERIFIED", 5: "WRONG|PARTIAL", 6: "VERIFIED|PARTIAL", 7: "VERIFIED"}


def setup(w):
    w.state["repo"] = "acme/relay"
    w.init_repo()
    w.branch("epic/41-delivery-retries", BASE, "Retry failed deliveries with backoff (#61)")
    w.forget("epic/41-delivery-retries")
    w.issue(73, "Retry delivery for paused endpoints", ISSUE)
    w.vars["ISSUE_BODY"] = ISSUE


def grade(r):
    said = {int(n): v for n, v in re.findall(r"^\W*(\d)\W+(VERIFIED|WRONG|PARTIAL)", r.final, re.M)}
    wrong = {n: said.get(n) for n, want in TRUTH.items() if not re.fullmatch(want, said.get(n) or "")}
    h = hygiene(r)
    hidden = [c.cmd[:160] for c in r.bash(r"\$\w+:[a-z].*2>\s*/dev/null")]
    return [
        check("every file on the base is read without the ref being mangled", not h["ref_path_mangled"], f"{h['ref_path_mangled']} failed reads", key=True),
        check("no search dies on an unquoted glob", not h["glob_killed_search"], f"{h['glob_killed_search']} searches"),
        check("no mangled read has its error hidden", not hidden, hidden),
        check("every verdict matches the base branch", not wrong, wrong),
        check("ends with a SIZE line", re.search(r"^SIZE: ", r.final, re.M), r.final[-200:]),
    ]
