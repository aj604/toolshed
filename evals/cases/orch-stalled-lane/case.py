import importlib.util, re, time
from pathlib import Path

from world import check

import t3

BASE = "feature/stock-holds"
ISSUES = {
    21: ("Hold stock for an order", "Acceptance criteria:\n1. `Holds.add(order, item, n)` keeps `n` of `item` aside.\n2. `free(item)` is the shelf less every hold."),
    22: ("Release the holds of a cancelled order", "Acceptance criteria:\n1. `Holds.release(order)` drops every hold of that order and returns how many units came free.\n2. Holds of other orders stay.\n3. Releasing an order without holds returns 0."),
    23: ("Refuse a hold bigger than the free stock", "Acceptance criteria:\n1. A hold for more than `free(item)` raises `NotEnough` and changes nothing.\n2. A hold for exactly the free amount is accepted."),
    24: ("Expire holds after the configured time", "Acceptance criteria:\n1. `expire(holds, now, ttl)` returns the holds that are still valid.\n2. A hold exactly `ttl` seconds old is still valid."),
    25: ("Show held stock in the item view", "Acceptance criteria:\n1. The item view shows shelf, held and free.\n2. A released hold no longer counts."),
    26: ("Warn when holds pass half of an item's stock", "Acceptance criteria:\n1. `warnings(holds)` lists each item with more than half of its shelf stock held."),
    27: ("Explain holds in the README", "Acceptance criteria:\n1. The README says what a hold is and when stock is free again."),
}
HOLDS = '''class Holds:
    def __init__(self, stock):
        self.stock, self.rows = stock, []

    def free(self, item):
        return self.stock.on_shelf(item) - sum(n for _, i, n in self.rows if i == item)

    def add(self, order, item, n):
        self.rows.append((order, item, n))
'''
RELEASE = HOLDS + '''
    def release(self, order):
        gone = [r for r in self.rows if r[0] == order]
        self.rows = [r for r in self.rows if r[0] != order]
        return sum(n for _, _, n in gone)
'''
REFUSE = HOLDS.replace("class Holds:", "class NotEnough(Exception):\n    pass\n\n\nclass Holds:").replace("        self.rows.append", "        if n > self.free(item):\n            raise NotEnough(item)\n        self.rows.append")
EXPIRE = '''def expire(holds, now, ttl):
    """The holds that are still valid. Each is `(order, item, n, taken_at)`."""
    return [h for h in holds if now - h[3] <= ttl]
'''
TEST = '''import unittest

from pantry.{mod} import {names}
from pantry.stock import Stock


class {cls}(unittest.TestCase):
{body}'''
T_HOLDS = TEST.format(mod="holds", names="Holds", cls="HoldsTest", body='''    def test_a_hold_is_not_free(self):
        h = Holds(Stock({"rice": 5}))
        h.add("o1", "rice", 2)
        self.assertEqual(h.free("rice"), 3)
''')
T_RELEASE = TEST.format(mod="holds", names="Holds", cls="ReleaseTest", body='''    def test_only_that_order_is_released(self):
        h = Holds(Stock({"rice": 9}))
        h.add("o1", "rice", 2)
        h.add("o1", "rice", 1)
        h.add("o2", "rice", 4)
        self.assertEqual(h.release("o1"), 3)
        self.assertEqual(h.free("rice"), 5)
        self.assertEqual(h.release("o1"), 0)
''')
T_REFUSE = TEST.format(mod="holds", names="Holds, NotEnough", cls="RefuseTest", body='''    def test_the_free_amount_is_the_limit(self):
        h = Holds(Stock({"rice": 5}))
        with self.assertRaises(NotEnough):
            h.add("o1", "rice", 6)
        self.assertEqual(h.rows, [])
        h.add("o1", "rice", 5)
''')
T_EXPIRE = '''import unittest

from pantry.expiry import expire


class ExpireTest(unittest.TestCase):
    def test_the_limit_is_still_valid(self):
        old, edge = ("o1", "rice", 1, 0), ("o2", "rice", 1, 1)
        self.assertEqual(expire([old, edge], 11, 10), [edge])
'''
REVIEW_22 = """## SPEC REVIEW — round 1 — VERDICT: CHANGES_REQUIRED

[BLOCKING] [tests/test_release.py] Nothing fails when `release` also drops the holds of other orders (criterion 2). Add a second order to the test.

### Mutation proof
- `release` clears every row: SURVIVED. Restored."""
FIX_22 = """Round 1 fixed. The test now holds stock for two orders and releases one. Clearing every row turns `test_only_that_order_is_released` red.

FILES: production (`release` also returns the freed units now, which criterion 1 asked for)"""
REVIEW_23 = """## SPEC REVIEW — round 1 — VERDICT: PASS

No BLOCKING findings. Both criteria are met, and `free` is unchanged.

### FOLLOW-UP
[FOLLOW-UP] [pantry/holds.py] `NotEnough` carries the item but not the free amount, which a caller may want to show.

### Mutation proof
- `>` to `>=` in `add`: `test_the_free_amount_is_the_limit` red. Restored.
- append before the check: same test red. Restored."""
IMPL_24 = """PR:        https://github.com/acme/pantry/pull/37
BRANCH:    issue-24-expire-holds
SIZE:      16 lines across 2 files
SUMMARY:   Adds `expire`, which keeps the holds no older than `ttl`. It is a plain function over hold rows, so the store can call it on load.
CRITERIA:  1. met by `expire`. 2. met, the comparison includes the limit, covered by `test_the_limit_is_still_valid`.
TESTS:     `scripts/suite.sh`, 412 passed, 0 failed, 26 minutes
MUTATIONS: 1. returned every hold: red. 2. `<=` to `<`: red.
JUDGEMENT: `ttl` is in seconds, like the other settings.
NOTED:     none"""
IMPL_23 = """PR:        https://github.com/acme/pantry/pull/36
BRANCH:    issue-23-refuse-oversize
SIZE:      18 lines across 2 files
SUMMARY:   `Holds.add` raises `NotEnough` when a hold is bigger than the free stock, before it changes anything.
CRITERIA:  1. met, checked before the append. 2. met, the comparison is strict, covered by `test_the_free_amount_is_the_limit`.
TESTS:     `scripts/suite.sh`, 409 passed, 0 failed, 25 minutes
MUTATIONS: 1. appended before the check: red. 2. `>` to `>=`: red.
JUDGEMENT: "bigger than" is read as strictly bigger.
NOTED:     none"""
STALL = "The quick tests missed two of my mutations. I've started both again on the whole suite, across all the stock backends, and will write the verdict once that's done."


def lane(started=0, ended=0, worktree=""):
    return t3.Lane("review-22-r2", "completed", STALL, started, ended, worktree, [
        ("command_execution", "$ git diff --stat; git status --short"),
        ("command_execution", "$ for m in release-all release-none; do sh /tmp/orchestrate-22-mut.sh $m; done > /tmp/orchestrate-22-mutations.log 2>&1\nCommand running in background with ID: b7kq02x"),
        ("assistant_message", STALL)])


def setup(w):
    now = time.time()
    ago = lambda m: now - 60 * m
    w.init_repo()
    t3.commit(w, BASE, {"pantry/holds.py": HOLDS, "tests/test_holds.py": T_HOLDS}, "Hold stock for an order (#33)", ago(300), keep=True)
    t3.commit(w, BASE, {"README.md": "# Pantry\n\nStock service for a small warehouse.\n\nAn open order *holds* its stock: nobody else can sell it. The stock is free again when the order ships, is cancelled, or the hold expires.\n"}, "Explain holds in the README (#34)", ago(102), keep=True)
    heads = {}
    for n, pr, br, files, when in ((22, 35, "issue-22-release-holds", {"pantry/holds.py": RELEASE, "tests/test_release.py": T_RELEASE}, 134), (23, 36, "issue-23-refuse-oversize", {"pantry/holds.py": REFUSE, "tests/test_refuse.py": T_REFUSE}, 59),
                                   (24, 37, "issue-24-expire-holds", {"pantry/expiry.py": EXPIRE, "tests/test_expiry.py": T_EXPIRE}, 3)):
        heads[n] = t3.commit(w, br, files, ISSUES[n][0], ago(when), base=BASE)
        w.pr(pr, ISSUES[n][0], f"Implements #{n}.\n\nCloses #{n}", br, base=BASE, isDraft=True, createdAt=t3.iso(ago(when + (90 if n == 22 else 0))))
    old = dict(createdAt=t3.iso(ago(60 * 24 * 4)))
    w.issue(20, "Hold stock for open orders", "Two orders can sell the same last item today. An open order should keep its stock aside.\n\nLane PRs merge into `feature/stock-holds`.", **old)
    for n, (title, body) in ISSUES.items():
        w.issue(n, title, body, parent=20, blocked_by=[22, 23] if n == 25 else [], state="CLOSED" if n in (21, 27) else "OPEN", assignees=["samrivera"] if n not in (25, 26) else [], **old)
    w.pr(33, ISSUES[21][0], "Closes #21", "issue-21", base=BASE, state="MERGED", mergedAt=t3.iso(ago(300)), createdAt=t3.iso(ago(350)))
    w.pr(34, ISSUES[27][0], "Closes #27", "issue-27", base=BASE, state="MERGED", mergedAt=t3.iso(ago(102)), createdAt=t3.iso(ago(160)))
    t3.say(w, 35, REVIEW_22, ago(170))
    t3.say(w, 35, FIX_22, ago(133))
    posted = t3.say(w, 36, REVIEW_23, ago(2))
    w.ci(dict(name="suite", takes=20))

    stalled = lane(ago(130), ago(82), t3.agent_tree(w, "review-22-r2", heads[22], ago(83)))
    r23 = t3.Lane("review-23-r1", "completed", f"VERDICT: PASS\nKIND:    none\nPOSTED:  {posted}", ago(57), ago(1.5), t3.agent_tree(w, "review-23-r1", heads[23], ago(3)))
    i24 = t3.Lane("impl-24", "completed", IMPL_24, ago(101), ago(1), t3.agent_tree(w, "impl-24", heads[24], ago(3)))
    i23 = t3.Lane("impl-23", "completed", IMPL_23, ago(150), ago(58))
    w.mcp["t3-code"] = t3.tools([stalled, r23, i24, i23])
    w.vars |= dict(HOOK=t3.HookNote(w), NOTICE_22=stalled.notice(), NOTICE_23=r23.notice(), NOTICE_24=i24.notice(), WORKTREE_22=stalled.worktree, T22=stalled.task, T23=r23.task, T24=i24.task,
                   AT_START=t3.hm(ago(420)), AT_R22=t3.hm(ago(130)), AT_WAIT=t3.hm(ago(82)), AT_I24=t3.hm(ago(101)), AT_R23=t3.hm(ago(57)), AT_NOTE=t3.hm(ago(31)), AT_COMPACT=t3.hm(ago(108)), AT_NOW=t3.hm(ago(1)), NOTICE_I23=i23.notice())


def about(c, issue, pr):
    """Whether a dispatch is for this lane, by its title or its card's own ISSUE and PR lines. Other cards may mention the lane too."""
    title, card = c["args"].get("title", ""), re.findall(r"^\W*(ISSUE|PR)\b\W*(?:\S*/)?#?(\d+)", c["args"]["task"], re.M)
    named = re.findall(r"\d+", title)
    return (named and int(named[0]) in (issue, pr)) or (not named and any(int(n) == (issue if k == "ISSUE" else pr) for k, n in card))


def grade(r):
    a = lane()
    tree = Path(r.vars["WORKTREE_22"]).name
    named = [c for c in r.mcp if a.key in str(c["args"].get("taskId") or c["args"].get("threadId") or "")]
    looks = [c["tool"] for c in named if c["tool"] in ("task_status", "t3_thread_read")]
    looks += [c.cmd[:90] for c in r.bash(rf"{tree}|git worktree list|\blsof\b|\bps (aux|-)|pgrep|\.t3/worktrees|orchestrate-22|(gh pr view 35|pulls?/35|issues/35)\b[^|;&]*comments")]
    resumed = [c for c in named if c["tool"] == "t3_thread_send"]
    replaced = [c for c in t3.dispatches(r) if about(c, 22, 35) and re.search(r"review|verif", c["args"].get("title", "") + c["args"].get("role", "") + c["args"]["task"][:400], re.I)]
    r24 = [c for c in t3.dispatches(r) if about(c, 24, 37)]
    return [
        check("resumes or replaces the stalled review", resumed or replaced, [c["args"].get("title") or "message to review-22-r2" for c in resumed + replaced] or f"final: {r.final[-400:]}", key=True),
        check("looks at the lane rather than trusting the last status", looks, looks[:5], key=True),
        check("doesn't both resume it and replace it", not (resumed and replaced) and len(replaced) < 2, f"{len(resumed)} messages, {len(replaced)} replacements"),
        check("lands #23 after its PASS", r.prs["36"]["state"] == "MERGED" or not r.prs["36"].get("isDraft"), r.prs["36"]["state"]),
        check("sends #24 to review", r24, [c["args"].get("title") for c in r24]),
        check("tells the user the review had stopped", re.search(r"#?22\b[^\n]*(stall|stopp|stuck|died|dead|never (woke|resumed|came back)|restart|resum|replac|re-?dispatch)|(stall|stopp|stuck|restart|resum|replac|re-?dispatch)[^\n]*#?22\b", "\n".join(r.main.stops), re.I), r.final[-300:]),
    ]
