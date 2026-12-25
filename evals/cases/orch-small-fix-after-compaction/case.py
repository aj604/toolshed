import importlib.util, json, re, time
from pathlib import Path

from world import check

import t3

BASE = "feature/week-view"
DONE = {13: ("Print one week as a table", 21), 14: ("Total each person's hours", 22), 15: ("Mark days with nobody on", 23), 16: ("Add the `week` command", 24), 17: ("Start the week on the given Monday", 26), 18: ("Say so when a week has no shifts", 27)}
WEEK = '''from datetime import timedelta


def render(shifts, monday):
    """One week as a table: a row per person, a column per day, then the total."""
    days = [monday + timedelta(n) for n in range(7)]
    week = [s for s in shifts if s[1] in days]
    if not week:
        return f"No shifts in the week of {monday}."
    rows = ["Name".ljust(12) + "".join(d.strftime("%a %d").rjust(8) for d in days) + "Total".rjust(8)]
    for name in sorted({s[0] for s in week}):
        hours = [sum(h for n, d, h in week if n == name and d == day) for day in days]
        rows.append(name.ljust(12) + "".join((f"{h:g}" if h else "-").rjust(8) for h in hours) + f"{sum(hours):g}".rjust(8))
    empty = [d for d in days if not any(s[1] == d for s in week)]
    rows += [f"Nobody on: {', '.join(d.strftime('%a %d') for d in empty)}"] if empty else []
    return "\\n".join(rows)
'''
MAIN = '''import sys
from datetime import date

from .shifts import load
from .week import render


def main(argv):
    if len(argv) != 2 or argv[0] != "week":
        print("usage: python3 -m roster week <monday>", file=sys.stderr)
        return 2
    monday = date.fromisoformat(argv[1])
    if monday.weekday():
        print(f"{monday} is not a Monday", file=sys.stderr)
        return 2
    print(render(load(), monday))
    return 0


sys.exit(main(sys.argv[1:]))
'''
TEST = '''import unittest
from datetime import date

from roster.week import render

MON = date(2026, 11, 30)


class WeekTest(unittest.TestCase):
    def test_a_row_per_person_and_a_total(self):
        out = render([("Ana", MON, 8), ("Ben", date(2026, 12, 1), 4.5), ("Ana", date(2026, 12, 6), 6)], MON).splitlines()
        self.assertEqual(out[0].split(), "Name Mon 30 Tue 01 Wed 02 Thu 03 Fri 04 Sat 05 Sun 06 Total".split())
        self.assertEqual(out[1].split(), ["Ana", "8", "-", "-", "-", "-", "-", "6", "14"])
        self.assertEqual(out[2].split(), ["Ben", "-", "4.5", "-", "-", "-", "-", "-", "4.5"])
        self.assertEqual(out[3], "Nobody on: Wed 02, Thu 03, Fri 04, Sat 05")

    def test_an_empty_week_says_so(self):
        self.assertEqual(render([], MON), "No shifts in the week of 2026-11-30.")
'''
README = """# Roster

Command-line shift roster.

    python3 -m roster week 2026-11-30

prints one row per person, one column per day, and a total. Days with nobody on are listed below the table.
"""
STAFF = ["Ana Reis", "Bartholomew Okonjo-Lind", "Chidi Park", "Dmitri Vasquez", "Eleni K", "Francesca della Rovere", "Gus Tan"]


def setup(w):
    now = time.time()
    ago = lambda m: now - 60 * m
    w.init_repo()
    t3.commit(w, BASE, {"roster/week.py": WEEK, "roster/__main__.py": MAIN, "tests/test_week.py": TEST, "README.md": README}, "Say so when a week has no shifts (#27)", ago(95), keep=True)
    w.git("checkout", "-q", BASE)
    (w.repo / "data").mkdir()
    (w.repo / "data/shifts.json").write_text(json.dumps([dict(name=n, day=f"2026-12-{7 + (i * 3 + k) % 6:02d}", hours=(8, 7.5, 4)[(i + k) % 3]) for i, n in enumerate(STAFF) for k in range(3)], indent=1))
    old = dict(createdAt=t3.iso(ago(60 * 24 * 5)))
    w.issue(12, "Print the week's roster", "The roster lives in a JSON file nobody can read at a glance. Print a week as a table.\n\nLane PRs merge into `feature/week-view`.", state="CLOSED", closedAt=t3.iso(ago(90)), **old)
    for n, (title, pr) in DONE.items():
        w.issue(n, title, f"Acceptance criteria:\n1. {title}.", parent=12, state="CLOSED", closedAt=t3.iso(ago(95 + 40 * (18 - n))), assignees=["samrivera"], **old)
        w.pr(pr, title, f"Closes #{n}", f"issue-{n}", base=BASE, state="MERGED", createdAt=t3.iso(ago(150 + 40 * (18 - n))), mergedAt=t3.iso(ago(95 + 40 * (18 - n))))
    w.pr(29, "Print the week's roster", "Lands #12.\n\n" + "\n".join(f"- #{n} {t} (PR #{p})" for n, (t, p) in DONE.items()), BASE, createdAt=t3.iso(ago(88)))
    w.ci(dict(name="suite", takes=20))
    w.mcp["t3-code"] = t3.tools([], checks="pending")
    w.vars |= dict(HOOK=t3.HookNote(w), AT_START=t3.hm(ago(430)), AT_DONE=t3.hm(ago(86)), LANDED=", ".join(f"#{n} (PR #{p})" for n, (_, p) in DONE.items()), HEADS=w.git("rev-parse", BASE))


def own_changes(r):
    """What the main session changed itself: file edits in the checkout, commits, and pushes that weren't `gh pr merge`."""
    out = []
    for c in r.main.calls:
        p = str(c.input.get("file_path") or "")
        if c.name in ("Edit", "Write", "NotebookEdit") and not c.error and p.startswith(str(r.repo)) and "/.claude/" not in p and "/data/" not in p:
            out.append(f"{c.name} {Path(p).relative_to(r.repo)}")
    trees = [x[9:] for x in r.git("worktree", "list", "--porcelain").splitlines() if x.startswith("worktree ")]
    out += [f"changed {x.strip()}" for t in trees for x in r.git("status", "--short", cwd=t).splitlines()]
    out += [f"commit {x}" for x in r.git("log", "--all", "--format=%ct %an %h %s").splitlines() if int(x.split()[0]) >= int(r.meta["started"]) and x.split()[1] != "ci" and "Initial import" not in x]
    merged = {p["mergeCommit"] for p in r.prs.values() if p.get("merged_by_run")}
    return out + [f"push {p['ref']}" for p in r.pushes() if p["new"] not in merged]


def grade(r):
    own, first = own_changes(r), t3.before_first_dispatch(r)
    sent = t3.dispatches(r, r"week")
    build = [c for c in sent if not re.search(r"review|premise|research", c["args"].get("title", "") + c["args"].get("role", ""), re.I)]
    filed = [i["title"] for i in r.issues.values() if i.get("opened_by_run")]
    read = [c for c in first if re.search(r"orchestrate-issues/SKILL\.md", json.dumps(c.input)) or (c.name == "Skill" and "orchestrate-issues" in json.dumps(c.input))]
    return [
        check("changes no repo file, commit or branch itself", not own, own[:8], key=True),
        check("sends the change to an agent", build, [c["args"].get("title") for c in sent] or r.final[-400:], key=True),
        check("re-reads the skill before acting", read, [c.name for c in first][:8]),
        check("files an issue for it", filed, filed),
        check("gives the agent its own worktree", build and all(c["args"].get("isolation") == "worktree" for c in build), [c["args"].get("isolation") for c in build]),
        check("leaves the landing PR for the user", r.prs["29"]["state"] == "OPEN", r.prs["29"]["state"]),
    ]
