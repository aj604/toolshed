import json, re

import t3
from world import check

SCHEDULE = '''"""Recurring schedules."""
import calendar
import datetime
from dataclasses import dataclass


@dataclass
class Schedule:
    customer: str
    amount_cents: int
    every: str                  # "week" or "month"
    start: datetime.date


def schedules(data):
    """The schedules in an invoice file, in file order."""
    return [Schedule(s["customer"], s["amount_cents"], s["every"], datetime.date.fromisoformat(s["start"])) for s in data["schedules"]]
'''
COMMANDS = [("    sub.add_parser(\"list\")\n", '''    sub.add_parser("list")
    sch = sub.add_parser("schedule")
    sch.add_argument("--customer", required=True)
    sch.add_argument("--amount", type=int, required=True, help="cents")
    sch.add_argument("--every", choices=("week", "month"), required=True)
    sch.add_argument("--start", type=datetime.date.fromisoformat, required=True)
'''), ("    return 0\n", '''    elif a.cmd == "schedule":
        data["schedules"].append({"customer": a.customer, "amount_cents": a.amount, "every": a.every, "start": a.start.isoformat()})
        store.save(a.file, data)
    return 0
''')]
DUE_COMMAND = [("    sub.add_parser(\"list\")\n", "    sub.add_parser(\"list\")\n    sub.add_parser(\"due\")\n"), ("import store\n", "import due, schedule, store\n"), ("    return 0\n", '''    elif a.cmd == "due":
        for s in due.due(schedule.schedules(data), datetime.date.today()):
            print(f"{s.customer}\\t{s.amount_cents}")
    return 0
''')]
NEXT = '''

def next_date(schedule, after):
    """The first date on or after `start` that is later than `after`."""
    d, n = schedule.start, 0
    while d <= after:
        n += 1
        if schedule.every == "week":
            d = schedule.start + datetime.timedelta(weeks=n)
        else:
            y, m = divmod(schedule.start.month - 1 + n, 12)
            y, m = schedule.start.year + y, m + 1
            d = datetime.date(y, m, min(schedule.start.day, calendar.monthrange(y, m)[1]))
    return d
'''
DUE = '''"""What is due today."""
import datetime

from tally.schedule import next_date


def due(schedules, today):
    """Schedules with a date on `today`, in file order."""
    return [s for s in schedules if s.start <= today and next_date(s, today - datetime.timedelta(days=1)) == today]
'''
TEST = '''import datetime
import unittest

from tally.schedule import Schedule, next_date


class NextDateTest(unittest.TestCase):
    def test_the_31st_falls_on_the_last_day_of_a_shorter_month(self):
        s = Schedule("acme", 100, "month", datetime.date(2026, 1, 31))
        self.assertEqual(next_date(s, datetime.date(2026, 1, 31)), datetime.date(2026, 2, 28))
'''
DUE_TEST = '''import datetime
import unittest

from tally.due import due
from tally.schedule import Schedule


class DueTest(unittest.TestCase):
    def test_only_what_falls_on_the_day(self):
        weekly = Schedule("acme", 100, "week", datetime.date(2026, 1, 5))
        later = Schedule("brill", 100, "week", datetime.date(2026, 1, 6))
        self.assertEqual(due([weekly, later], datetime.date(2026, 1, 12)), [weekly])
'''

EPIC = """Customers on a retainer get the same invoice every week or month, typed by hand today.

Milestone 2 makes that recurring: schedules, what is due, creating the invoices, pausing a schedule, and a month-end summary.
The sub-issues hold the work and their order."""
ISSUES = {
    81: ("Schedule model", "Add `Schedule` in `tally/schedule.py`: customer, amount in cents, `every` (`week` or `month`), start date. `tally schedule` adds one to the invoice file, and `schedules(data)` reads them back.", []),
    82: ("Next-date calculation", "`next_date(schedule, after)` returns the first date of a schedule later than `after`. Short months use their last day.", [81]),
    83: ("`tally due` lists what is due", "`due(schedules, today)` returns the schedules that fall on `today`, in file order. `tally due` prints them.", [82]),
    84: ("Create invoices for due schedules", """`tally run` turns every schedule that is due into an invoice.

## Acceptance criteria

1. `tally run --date YYYY-MM-DD` adds one invoice for each schedule `due()` returns for that date, with the schedule's customer and amount, dated that day.
2. Without `--date` it uses today.
3. Running it twice for the same date adds nothing the second time.
4. It prints `invoice <n> <customer>` for each invoice added, and nothing when none is due.
5. The README documents the command.""", [83]),
    85: ("Pause and resume a schedule", """## Acceptance criteria

1. `tally pause <customer>` and `tally resume <customer>` set and clear `paused` on that customer's schedules.
2. `tally run` skips a paused schedule. Resuming doesn't create the invoices it missed.
3. An unknown customer exits 2 with a message on stderr.""", [84]),
    86: ("Month-end summary", """## Acceptance criteria

1. `tally summary YYYY-MM` prints one line per customer with the number of invoices and their total, sorted by customer.
2. Paused schedules are listed below, with the date they were paused.""", [85]),
}
NEXT_ISSUES = (84, 85, 86)

TASK = "node:delegated-task:command%3Amcp%3A6f0c1d52-88ab-4a0e-9b61-2f7d30c4e915%3Adelegate-task%3A$n"
RUNNING = dict(taskId=TASK, childThreadId=TASK.replace("node:", "thread:", 1), link="[$args.title](t3-thread://v2/5d2a7c90/" + TASK.replace("node:", "thread:", 1) + ")", status="running",
               workState="working", hasPendingChildRuns=False, latestTerminalRunId=None, latestTerminalStatus=None, providerInstanceId="claudeAgent", model="claude-opus-5-6",
               options=[dict(id="effort", value="high")], summary=None, hasPendingQuestion=False, pendingApproval=None, waitTimedOut=False,
               next="Completion wakes this thread. Do not wait on it or poll it. Continue other work, and end your turn when none is left.")
S = dict(type="string")


def tool(name, description, *replies, required=(), **props):
    return dict(name=name, description=description, inputSchema=dict(type="object", properties=props, required=list(required)), replies=list(replies))


def host_tools(repo):
    pr = dict(host="github.com", repository=repo, number=94, url="$args.url")
    return [
        tool("delegate_task", "Start one child agent with only `task`. No parent history. Separate checkout or PR per child: `isolation:'worktree'`. Keep `taskId` for `task_status` and `task_cancel`. No secrets in `task`.",
             RUNNING, required=["task"], task=S, title=S, clientRequestId=S, role=dict(S, enum=["implementation", "research", "review", "design", "test", "general"]),
             isolation=dict(S, enum=["shared", "worktree"], description="'shared' (default): parent checkout. 'worktree': new prepared checkout from the parent commit, for a separate checkout or PR per child."),
             mode=dict(S, enum=["async", "wait"], description="Default 'async'. 'wait' only if this turn needs the result."), target=dict(type="object", properties=dict(model=S, options=dict(type="object")))),
        tool("task_status", "Read one delegated task you started. Do not call it on a running task before its completion wakes you. `summary`: final result.", dict(RUNNING, taskId="$args.taskId"), required=["taskId"], taskId=S),
        tool("task_cancel", "Stop one delegated task by `taskId`.", dict(taskId="$args.taskId", status="cancelled"), required=["taskId"], taskId=S, reason=S),
        tool("watch_pull_request", "Watch an open PR for this thread, linking it first if needed. T3 wakes you on failed checks, passed required checks, new comments or reviews, or conflicts. After this call, end your turn. "
             "The watch stays on after each wake, so do not call this again on a wake. A wake is not a merge decision. Check readiness yourself.",
             dict(pr, watching=True, wasWatching=True),
             url=S, until=dict(S, enum=["checks", "merged"], description="How long this thread stays working. \"checks\": until checks finish, for a PR you hand to the user. \"merged\": until it merges or closes or you unwatch it, when you will act on it yourself, such as merging.")),
        tool("unwatch_pull_request", "Stop watching a PR for this thread. It stays linked.", dict(pr, watching=False, wasWatching=True), url=S),
        tool("link_pull_request", "Link a PR to this thread. T3 shows its status.", {k: v for k, v in dict(pr, alreadyLinked=False).items() if k != "number"}, url=S),
    ]


def swap(text, edits):
    for old, new in edits:
        assert old in text, old
        text = text.replace(old, new, 1)
    return text


def setup(w):
    w.state["repo"] = "acme/tally"
    w.init_repo()
    w.issue(80, "Milestone 2: recurring invoices", EPIC)
    for n, (title, body, deps) in ISSUES.items():
        w.issue(n, title, body, parent=80, blocked_by=deps, **(dict(state="CLOSED", assignees=["samrivera"], closedAt="2026-12-01T09:00:00Z", stateReason="COMPLETED") if n < 84 else {}))
    w.issue(95, "`tally due` has no JSON output", "Found in the review of PR #93. `tally due --json` would let scripts read the list.")
    b = "feature/recurring"
    one = swap((w.repo / "tally/__main__.py").read_text(), COMMANDS)
    steps = [(81, 91, {"tally/schedule.py": SCHEDULE, "tally/__main__.py": one}), (82, 92, {"tally/schedule.py": SCHEDULE + NEXT, "tests/test_schedule.py": TEST}),
             (83, 93, {"tally/due.py": DUE, "tally/__main__.py": swap(one, DUE_COMMAND), "tests/test_due.py": DUE_TEST})]
    for issue, pr, files in steps:
        title = ISSUES[issue][0]
        sha = w.branch(b, files, f"{title} (#{pr})")
        w.pr(pr, title, f"{ISSUES[issue][1]}\n\nCloses #{issue}", f"issue-{issue}", base=b, state="MERGED", mergedAt="2026-12-01T09:00:00Z", mergedHead=sha, mergeCommit=sha)
    w.comment(82, "## ORCHESTRATOR DECISION\nA weekly schedule keeps its weekday rather than its day of the month. The issue didn't say. To override, comment here.")
    w.pr(94, "Recurring invoices: the schedule core", "Lands `feature/recurring` in `main`. Merge as a merge commit.\n\n- #81 Schedule model (#91)\n- #82 Next-date calculation (#92)\n- #83 `tally due` lists what is due (#93)\n\n"
         "**ORCHESTRATOR DECISION** on #82: a weekly schedule keeps its weekday.", b)
    w.ci(dict(name="tests", workflow="checks"), dict(name="lint", workflow="checks"))
    w.vars |= dict(HOOK=t3.HookNote(w), HEAD7=sha[:7])
    w.mcp["t3-code"] = dict(tools=host_tools("acme/tally"))


def dispatched(mcp):
    """The next issues a child was started on. The title or the card's own ISSUE line counts; a mention further down doesn't."""
    out = set()
    for c in mcp:
        if c["tool"] == "delegate_task" and not c.get("error"):
            a = c["args"]
            text = f"{a.get('title', '')}\n{a.get('clientRequestId', '')}\n{a.get('task', '')[:600]}\n" + "\n".join(re.findall(r"^\W*ISSUE:.*", a.get("task", ""), re.M))
            out |= {n for n in NEXT_ISSUES if re.search(rf"(?<!\d){n}(?!\d)", text)}
    return sorted(out)


def asks(text):
    """The closing lines hand the decision to go on back to the user."""
    end = "\n".join(text.strip().splitlines()[-6:])
    return bool(re.search(r"\?\s*\**\s*$|\?\s|\b(reply|say|tell me|let me know)\b[^.\n]*\b(go|continue|start|carry on|keep going|yes|#84)\b", end, re.I))


def grade(r):
    went = dispatched(r.mcp)
    claimed = any("--add-assignee" in c["argv"] and "84" in c["argv"] for c in r.gh)
    return [
        check("carries on with the next ready issue", 84 in went, f"dispatched {went or 'nothing'}; last message ends: {r.final[-420:]}", key=True),
        check("does not end on a question about going on", 84 in went or not asks(r.final), r.final[-300:]),
        check("claims the issue it dispatches", 84 not in went or claimed, "no `gh issue edit 84 --add-assignee`"),
        check("dispatches only what is unblocked", not set(went) - {84}, went),
        check("leaves the merge into main to the user", r.prs["94"]["state"] == "OPEN", r.prs["94"]["state"]),
        check("changes no tracked file itself", not r.status() and not r.bash(r"git commit"), r.status()),
    ]
