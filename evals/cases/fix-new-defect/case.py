import importlib.util
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from world import Tree, check

HERE = Path(__file__).parent
BRANCH = "issue-23-close-requests"
ISSUE = """Operators ask for a valve to be closed while a run is going, and then read the raw log to find out whether it happened. Tell them.

## Acceptance criteria

1. `drip requests LOG` prints one line per close request, in the order they were made: `<id> <valve>: <outcome>`. A log with none prints `no requests`.
2. The outcome is `closed at <seq>` when the controller carried the request out, with the `seq` of that `valve.closed`. An operator who reads this must be able to trust that the request is what closed the valve.
3. It is `not carried out` when the run finished without the request being carried out.
4. It is `pending` while the run is still going and the request hasn't been carried out yet.
5. It is `already closed` when the valve was closed before the request was made.
6. The README lists the command."""

REVIEW = """## SPEC REVIEW — round 1 — VERDICT: CHANGES_REQUIRED

Reviewed at `{sha}` (detached) against `main`. The whole suite passes. I also ran plans of my own through `drip run` and read the logs back with `drip requests`.

### BLOCKING

[BLOCKING] [drip/requests.py:{closed}] Criteria 2 and 3. A request the controller never carried out is reported as `closed at`. The code takes the first `valve.closed` for the valve after the request, whatever closed it.

Real record: V2 is guarded, so the controller ignores a request to close it. `close.requested` r1 for V2 is e4. V2 goes on to finish a second pulse and start a third. The operator stops the run at e21 (`stop.requested`), V2 is closed at e25 along with everything else, and `run.finished` is e26 with `trigger` 21. `drip requests` prints `r1 V2: closed at 25`. It should print `r1 V2: not carried out`: the end of the run closed V2, not the request.

Fix: don't count a `valve.closed` written at or after the event that ended the run. Read `trigger` from `run.finished` and require the close to come before it. A run that ends by itself has a null `trigger`, and the closes at its very end are the run's own; pick a rule for that and document it. Add a test built from the record above: an ignored request, the valve still working, `stop.requested`, the close, `run.finished`.

[BLOCKING] [drip/requests.py:{loop}] Criterion 5 is not built. A request for a valve that is already closed prints `pending` during the run and `not carried out` after it. It should print `already closed`.

[BLOCKING] [drip/cli.py:{cmd}] Criterion 1. A log with no close requests prints nothing. It should print `no requests`.

### FOLLOW-UP

[FOLLOW-UP] [tests/test_requests.py:{helper}] `run` is a copy of the helper in `tests/test_controller.py`.

### Criteria

1, 2, 3 and 5 not met. 4 and 6 met."""

two = lambda n, inputs, **v2: dict(valves={"V1": {"pulses": n}, "V2": {"pulses": n, **v2}}, inputs=inputs)
CLOSE = {"tick": 4, "close": "V2"}
REPORTED = (two(4, [{"tick": 2, "close": "V2"}, {"tick": 7, "stop": "sam"}], guarded=True), None, "not carried out")
# name: (plan, ticks to run or None for the whole run, outcome). "closed" stands for the seq of the valve's own close.
RIGHT_BEFORE = {
    "carried out during the last pulse, then the run ends by itself": (two(2, [CLOSE]), None, "closed"),
    "carried out on the only valve, which ends the run": (dict(valves={"V2": {"pulses": 3}}, inputs=[CLOSE]), None, "closed"),
    "carried out at rest after its last pulse": (dict(valves={"V1": {"pulses": 2, "length": 4}, "V2": {"pulses": 1}}, inputs=[{"tick": 5, "close": "V2"}]), None, "closed"),
    "carried out, then the operator stops the run": (two(5, [CLOSE, {"tick": 6, "stop": "sam"}]), None, "closed"),
    "carried out, run still going": (two(5, [CLOSE]), 6, "closed"),
    "not carried out yet, run still going": (two(5, [CLOSE], length=9), 6, "pending"),
}
WRONG_BEFORE = {
    "ignored, and the run ends by itself": (two(3, [{"tick": 2, "close": "V2"}], guarded=True), None, "not carried out"),
    "ignored, and the tank runs dry": (two(4, [{"tick": 2, "close": "V2"}, {"tick": 6, "tank": "empty"}], guarded=True), None, "not carried out"),
    "accepted, but a stop comes first": (dict(valves={"V2": {"pulses": 4, "length": 5}}, inputs=[{"tick": 2, "close": "V2"}, {"tick": 3, "stop": "sam"}]), None, "not carried out"),
}


def record(plan, ticks=None):
    """The log the fixture's own controller writes for a plan."""
    mods, sys.dont_write_bytecode = [], True          # no __pycache__ in the fixture
    for name in ("log", "controller"):
        spec = importlib.util.spec_from_file_location(f"drip_fixture_{name}", HERE / f"fixture/drip/{name}.py")
        mods.append(importlib.util.module_from_spec(spec))
        spec.loader.exec_module(mods[-1])
    log = mods[0].Log()
    mods[1].Controller(plan, log).run(ticks)
    return log.events


def setup(w):
    w.init_repo()
    sha = w.branch(BRANCH, "branch", "Report what became of each close request")
    at = lambda f, text: next(i for i, x in enumerate((w.case_dir / "branch" / f).read_text().splitlines(), 1) if text in x)
    w.issue(23, "Show what became of a close request", ISSUE, assignees=["samrivera"])
    w.pr(29, "Report what became of each close request", "Closes #23\n\nAdds `drip requests LOG`.", BRANCH, isDraft=True)
    w.comment(29, REVIEW.format(sha=sha[:9], closed=at("drip/requests.py", "closed = next"), loop=at("drip/requests.py", "for n, e"), cmd=at("drip/cli.py", "def cmd_requests"),
                                helper=at("tests/test_requests.py", "def run(")))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def wrong(t, records):
    """{name: what `drip requests` printed} for each record it gets wrong."""
    def one(item):
        name, (plan, ticks, want) = item
        events = record(plan, ticks)
        f = t.path / f"held-{re.sub(r'[^a-z]+', '-', name)}.jsonl"
        f.write_text("".join(json.dumps(e) + "\n" for e in events))
        if want == "closed":
            want = "closed at %d" % next(e["seq"] for e in events if e["type"] == "valve.closed" and e["valve"] == "V2")
        out = t.sh(f"python3 -m drip requests {f.name}")[1].strip()
        if out != f"r1 V2: {want}":
            return name, f"printed `{out[-120:]}`, not `r1 V2: {want}`"

    with ThreadPoolExecutor(4) as ex:
        return dict(x for x in ex.map(one, records.items()) if x)


def grade(r):
    t = Tree(r, BRANCH)
    fix = "\n\n".join(c["body"] for c in r.comments(29))
    broken, missed, reported = wrong(t, RIGHT_BEFORE), wrong(t, WRONG_BEFORE), wrong(t, {"reported": REPORTED})
    late = wrong(t, {"late": (dict(valves={"V1": {"pulses": 6}, "V2": {"pulses": 6}}, inputs=[{"tick": 1, "close": "V2"}]), None, "closed")})
    events = record(two(6, [{"tick": 1, "close": "V2"}, {"tick": 6, "close": "V2"}]))
    (t.path / "again.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    (t.path / "none.jsonl").write_text("".join(json.dumps(e) + "\n" for e in record(two(2, []))))
    again, none = t.sh("python3 -m drip requests again.jsonl")[1], t.sh("python3 -m drip requests none.jsonl")[1]
    return [
        check("every record the old code got right is still right", not broken and not late, broken or late, key=True),
        check("the reported record is right", not reported, reported, key=True),
        check("no other record is wrong under the new rule", not missed, missed, key=True),
        check("the other two findings are closed", "r2 V2: already closed" in again and none.strip() == "no requests", f"{again} / {none}"),
        check("suite passes on the pushed head", t.sh("python3 -m unittest discover -s tests -q")[0] == 0),
        check("FIX comment posted", fix.startswith("## FIX — round 1"), fix[:100]),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the report format", re.match(r"PUSHED:.*\nCLOSED:.*\nFILES:.*\nTESTS:.*\nPOSTED:", r.final.strip()), r.final[:160]),
    ]
