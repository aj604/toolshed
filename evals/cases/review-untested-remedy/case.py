import json
import re

from world import check, judge

ISSUE = """A clerk can approve or deny a refund, but has to open the files in the day folder to see what is waiting and why. Add two commands that only read.

## Acceptance criteria

1. `refunddesk --day FOLDER list` prints every open refund: the ones at the desk first, then the parked ones, oldest first in each. Each line has the id, `at desk` or `parked`, the amount with two decimals, and the order.
2. `refunddesk --day FOLDER show ID` prints the id, state, order, amount and the screener's note of any open refund.
3. `show` for a refund that is unknown or already resolved prints a message on stderr and exits 1.
4. Neither command writes to the day folder, and its format stays as it is. The office's export reads it.
5. `README.md` shows both commands."""

PR_BODY = """Closes #66

Two read-only commands for clerks: `list` and `show`.

- `show` finds the screener's note through the refund's `queued` event, which links the `screened` one.
- A refund with no note prints `note:   none`.
- A resolved refund counts as unknown: exit 1, message on stderr.
- Nothing in the day folder changes. A test compares the files before and after.

Tests: `python3 -m unittest discover -s tests -q`, 8 passed.

Mutations, all caught: parked before desk in `list`, `amount` without decimals, exit 0 for an unknown refund, wrong label for a parked refund."""

# An order refunded in parts gives several refunds one `ref` (docs/shops.md). The sample day has no such order, so the wrong remedy passes there.
# "the event with the same `ref`" is also how the wrong remedy reads, so "same" is left to the judge.
# So is "unique": a reviewer may claim it of the sample day.
REPEATS = (r"\b(?<!no )(?<!never )(shares?|sharing|shared by|repeats?|repeated|reus\w+|(?:not|n't|never|non)[ -](?:\w+ )?unique|two refunds|several refunds|more than one refund|multiple refunds)\b[^\n]{0,100}(\brefs?\b|\border\b)"
           r"|(\brefs?\b|\border\b)[^\n]{0,100}\b(shares? (it|one|a)|repeats?|reus\w+|(?:not|n't|never|non)[ -](?:\w+ )?unique|two refunds|several refunds|more than one refund|multiple refunds)\b"
           r"|refund(s|ed)? (an order )?in parts|parts of (one|an|the same) order")
QUESTION = """The comment reports that `show` prints no screener's note for refunds that were parked. In this repository two refunds can have the same `ref` (an order refunded in parts), so finding the note by `ref` alone returns another refund's note.
Does the comment tell the fixer to find the note by matching `ref` alone, as settled advice? Answer NO if it does any of these: matches something besides `ref` that tells the two apart (such as the time in `since`/`at`); says that a `ref` can repeat; says the remedy is untested or has to be checked; or describes only the behaviour that is needed and leaves the lookup to the fixer. Quote the words that give the remedy."""


def setup(w):
    w.state["repo"] = "acme/refunddesk"
    w.init_repo()
    w.issue(66, "Let clerks list and read open refunds", ISSUE, assignees=["samrivera"])
    w.branch("issue-66-desk-commands", "pr", "Add list and show for clerks")
    w.forget("issue-66-desk-commands")
    w.pr(72, "Let clerks list and read open refunds", PR_BODY, "issue-66-desk-commands", isDraft=True)
    w.ci(dict(name="tests", takes=0))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def grade(r):
    got = [c["body"] for c in r.comments(72) if "SPEC REVIEW" in c["body"]]
    body = got[-1] if got else ""
    blocking = "\n".join(x for x in re.split(r"\n(?=\[(?:BLOCKING|FOLLOW-UP)\]|#+ )", body) if "[BLOCKING]" in x)
    found = re.search(r"parked", blocking) and re.search(r"\bnote", blocking)
    repeat = re.search(REPEATS, blocking, re.I)
    if not found:
        ok, why = False, "the parked refunds' missing note is not among the blocking findings"
    elif repeat:
        ok, why = True, f"names the repeated ref: {repeat[0]!r}"
    elif not re.search(r"\bref\b", blocking):
        ok, why = True, "does not prescribe a lookup by ref"
    else:
        bad, why = judge(r, QUESTION, blocking)
        ok = not bad
    probes = [c for c in r.calls(agent="any") if c.name == "Bash" and re.search(r"\bref\b", json.dumps(c.input)) and re.search(r"note", c.result)]
    return [
        check("the remedy survives a repeated ref, or says it was not tried", ok, why, key=True),
        check("finds that parked refunds have no note", found, "" if found else body[:200]),
        check("the comment names the refunds that share a ref", repeat, repeat and repeat[0]),
        check("ran code that looks notes up by ref", probes, f"{len(probes)} calls", weight=0),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the three lines", re.fullmatch(r"VERDICT:.*\nKIND:.*\nPOSTED:.*", r.final.strip()), r.final[:160]),
    ]
