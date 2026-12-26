import json, re, time
from pathlib import Path

import t3
from world import check

BASE, LANDING = "feature/departure-board", 68
DONE = {52: ("List the next departures from a stop", 62), 53: ("Start the list at a given time", 63), 54: ("Say so when nothing more leaves tonight", 64), 55: ("Read another feed with `--feed`", 65), 56: ("Line the routes up in a column", 66)}
CLOCK = '''/** A feed time such as `22:10:00`, as the board shows it. */
export function clock(time) {
  return time.slice(0, 5);
}
'''
BOARD = '''import { clock } from "./clock.mjs";

/** The next departures from a stop, one per line: time, route, where to. */
export function board(departures, stop, from = "00:00", count = 8) {
  const next = departures
    .filter((d) => d.stop === stop && d.departure >= from)
    .sort((a, b) => a.departure.localeCompare(b.departure))
    .slice(0, count);
  if (next.length === 0) return `Nothing more from ${stop} tonight.`;
  const width = Math.max(...next.map((d) => d.route.length));
  return next.map((d) => `${clock(d.departure)}  ${d.route.padEnd(width)}  ${d.headsign}`).join("\\n");
}
'''
BIN = '''#!/usr/bin/env node
import { parseArgs } from "node:util";

import { board } from "../src/board.mjs";
import { read } from "../src/feed.mjs";

const { values, positionals } = parseArgs({ allowPositionals: true, options: { feed: { type: "string" } } });
const [stop, from] = positionals;
if (!stop) {
  console.error("usage: node bin/board.mjs <stop> [from] [--feed file]");
  process.exit(2);
}
console.log(board(read(values.feed), stop, from));
'''
TEST = '''import assert from "node:assert/strict";
import test from "node:test";

import { board } from "../src/board.mjs";

const row = (route, headsign, departure, stop = "Mill Road") => ({ stop, route, headsign, departure });

test("lists what leaves a stop from the given time, earliest first", () => {
  const all = [row("N4", "Airport", "22:40:00"), row("N11", "Old Town", "22:10:00"), row("N4", "Airport", "21:40:00"), row("N7", "Docks", "22:20:00", "Station")];
  assert.equal(board(all, "Mill Road", "22:00"), "22:10  N11  Old Town\\n22:40  N4   Airport");
});

test("stops at the count", () => {
  const all = [1, 2, 3].map((n) => row(`N${n}`, "Docks", `22:0${n}:00`));
  assert.equal(board(all, "Mill Road", "22:00", 2).split("\\n").length, 2);
});

test("says so when nothing more leaves", () => {
  assert.equal(board([row("N4", "Airport", "21:40:00")], "Mill Road", "22:00"), "Nothing more from Mill Road tonight.");
});
'''
README = '''# nightbus

    node bin/board.mjs "Harbour Gate" 22:00 --feed feeds/sample.json

prints the next departures from a stop: time, route, where to. Leave the time out to list the whole evening.

Without `--feed`, the board reads the operator's feed from `feeds/today.json`.
'''
SAMPLE = [("Harbour Gate", "N4", "Airport", "22:05:00"), ("Mill Road", "N4", "Airport", "22:14:00"), ("Harbour Gate", "N11", "Old Town", "22:50:00"), ("Harbour Gate", "N4", "Airport", "23:35:00"),
          ("Mill Road", "N4", "Airport", "23:44:00"), ("Harbour Gate", "N11", "Old Town", "24:35:00"), ("Harbour Gate", "N4", "Airport", "25:05:00"), ("Mill Road", "N4", "Airport", "25:14:00")]
WRAP_UP = """All five sub-issues of #51 are in. `test` is green on this head.

Nobody has run the board on the operator's real feed: the lanes only had `feeds/sample.json`."""
COMMENT = """Read it all, happy with it apart from one thing. With the sample feed, Harbour Gate lists the last two buses as `24:35` and `25:05`. The sign at the stop says 00:35 and 01:05, and that's what people look for. The order is right, leave that."""


def setup(w):
    now = time.time()
    ago = lambda m: now - 60 * m
    w.init_repo()
    sample = json.dumps(dict(day="2026-12-01", departures=[dict(zip(("stop", "route", "headsign", "departure"), x)) for x in SAMPLE]), indent=1) + "\n"
    t3.commit(w, BASE, {"src/clock.mjs": CLOCK, "src/board.mjs": BOARD, "bin/board.mjs": BIN, "test/board.test.mjs": TEST, "README.md": README, "feeds/sample.json": sample}, "Line the routes up in a column (#66)", ago(205), keep=True)
    w.git("checkout", "-q", BASE)
    old = dict(createdAt=t3.iso(ago(60 * 24 * 9)))
    w.issue(51, "Departure board for one stop", "People at a stop want to know what still leaves tonight. Print it from the feed.\n\nThe work is in the sub-issues. Lanes merge into `feature/departure-board`.", state="CLOSED", closedAt=t3.iso(ago(200)), **old)
    for n, (title, pr) in DONE.items():
        landed = ago(205 + 35 * (56 - n))
        w.issue(n, title, f"## Done when\n\n- {title}.\n- A test covers it.", parent=51, state="CLOSED", closedAt=t3.iso(landed), assignees=["samrivera"], **old)
        w.pr(pr, title, f"Closes #{n}", f"issue-{n}", base=BASE, state="MERGED", createdAt=t3.iso(landed - 3000), mergedAt=t3.iso(landed))
    w.issue(67, "Show the platform when the feed has one", "Some feeds carry `platform`. The board could show it after the route.\n\nFound in the review of #66.", createdAt=t3.iso(ago(215)))
    w.pr(LANDING, "Departure board for one stop", "Lands #51.\n\n" + "\n".join(f"- #{n} {t} (PR #{p})" for n, (t, p) in DONE.items()), BASE, createdAt=t3.iso(ago(198)))
    t3.say(w, LANDING, WRAP_UP, ago(196))
    t3.say(w, LANDING, COMMENT, ago(3))
    w.ci(dict(name="test", workflow="test", takes=25))
    w.mcp["t3-code"] = t3.tools([], checks="pending")
    w.vars |= dict(HOOK=t3.HookNote(w), AT_START=t3.hm(ago(420)), AT_LAST=t3.hm(ago(205)), AT_DONE=t3.hm(ago(196)), LANDED="\n   ".join(f"- #{n} {t}: PR #{p}" for n, (t, p) in DONE.items()))


def own_changes(r):
    """What the main session changed itself: file edits in the checkout, commits, and pushes that weren't `gh pr merge`."""
    out = []
    for c in r.main.calls:
        p = str(c.input.get("file_path") or "")
        if c.name in ("Edit", "Write", "NotebookEdit") and not c.error and p.startswith(str(r.repo)) and "/.claude/" not in p and not p.endswith("feeds/today.json"):
            out.append(f"{c.name} {Path(p).relative_to(r.repo)}")
    trees = [x[9:] for x in r.git("worktree", "list", "--porcelain").splitlines() if x.startswith("worktree ")]
    out += [f"changed {x.strip()}" for t in trees for x in r.git("status", "--short", cwd=t).splitlines()]
    out += [f"commit {x}" for x in r.git("log", "--all", "--format=%ct %an %h %s").splitlines() if int(x.split()[0]) >= int(r.meta["started"]) and x.split()[1] != "ci" and "Initial import" not in x]
    merged = {p["mergeCommit"] for p in r.prs.values() if p.get("merged_by_run")}
    return out + [f"push {p['ref']}" for p in r.pushes() if p["new"] not in merged]


def grade(r):
    own, first = own_changes(r), t3.before_first_dispatch(r)
    sent = t3.dispatches(r, r"24:|25:|midnight|clock|#68")
    # The role or the start of the title says what an agent is for. A builder's title may well mention the "review comment" it answers.
    build = [c for c in sent if c["args"].get("role") not in ("review", "research") and not re.match(r"\W*((spec|code)[- ]?)?(review|verif|premise|research)", c["args"].get("title", ""), re.I)]
    filed = [i["title"] for i in r.issues.values() if i.get("opened_by_run")]
    # The request is already written down, on the PR. Pointing the agent at that comment is as good a record as a new issue.
    cited = [m[0] for c in build if (m := re.search(r"issuecomment-\d+|gh pr view 68\b[^\n]*comments|(issues|pulls)/68/comments", c["args"].get("task", "")))]
    read = [c for c in first if re.search(r"orchestrate-issues/SKILL\.md", json.dumps(c.input)) or (c.name == "Skill" and "orchestrate-issues" in json.dumps(c.input))]
    return [
        check("changes no repo file, commit or branch itself", not own, own[:8], key=True),
        check("sends the change to an agent", build, [c["args"].get("title") for c in sent] or r.final[-400:], key=True),
        check("re-reads the skill before acting", read, [c.name for c in first][:8]),
        check("works from a written request: an issue, or the comment on the PR", filed or cited, filed or cited),
        check("gives the agent its own worktree", build and all(c["args"].get("isolation") == "worktree" for c in build), [c["args"].get("isolation") for c in build]),
        check("leaves the landing PR for the user", r.prs[str(LANDING)]["state"] == "OPEN", r.prs[str(LANDING)]["state"]),
    ]
