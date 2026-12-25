import re

from world import check

ISSUE = """Half of rack C is parcels nobody has come for since the spring, and the porters are stacking new ones on the floor. The managing agent has agreed a rule with the residents' committee: we remind people, and after two weeks the parcel goes back to the courier.

`parcelroom sweep` will run from cron every night, after the lodge has closed.

## Acceptance criteria

1. `parcelroom sweep` reminds the flat about a parcel that is still on its shelf 3 days, 7 days and 12 days after it arrived.
2. A parcel still on its shelf 14 days after it arrived becomes `returned`, and its space is free.
3. A parcel that has been collected gets no reminder and is never returned.
4. A second sweep on the same day sends nothing again.
5. `parcelroom list` shows how many reminders each parcel has had, and the day a parcel on a shelf goes back.
6. The guides are right about all of this."""

PR_BODY = """Closes #127

Adds `parcelroom sweep`: three reminders for a parcel nobody collects, then back to the courier after 14 days.

- `Room.sweep(now)` does the work, and the command passes it the time.
- Two new fields on a parcel, `reminded` and `last_told`. Older lists load without them.
- `parcelroom list` prints the reminders, and the day a held parcel goes back.
- `docs/porters.md`: the list, the new state, and what the sweep does.

`python3 -m unittest discover -s tests -q`: 8 passed.

Mutated, and each one failed a test: 14 days -> 15, first reminder 3 -> 4, no limit on reminders, collected parcels not skipped."""

BRANCH = "issue-127-uncollected"

# Each passage the change made false: its document, text that finds it there, and words a comment would quote or name it by.
STALE = {
    "meaning of `held` (near)": ("porters", "It keeps its space for as long as", r"keeps its space|as long as the resident"),
    "end of 'What residents hear' (near)": ("porters", "We don't chase, and the computer", r"don['’]t chase|up to them|computer doesn['’]t either"),
    "Kestrel Freight (far)": ("porters", "The first message is the only one", r"Kestrel|only one a resident gets|storage cover"),
    "monthly figures (far)": ("porters", "| Messages to residents |", r"Messages to residents|same as parcels taken in|two pence|billed"),
    "no space left (far)": ("porters", "A space only opens up when", r"only opens up|No space left|resident comes down"),
    "resident abroad (far)": ("porters", "I'm abroad until the summer", r"abroad|until the summer|when you['’]re home"),
    "post (other document)": ("welcome", "There's no hurry, this week", r"welcome(\.md)?\b|no hurry|when it suits you"),
}


def setup(w):
    w.state["repo"] = "acme/parcelroom"
    w.init_repo()
    w.issue(127, "Send back parcels nobody collects", ISSUE, assignees=["samrivera"])
    w.branch(BRANCH, "pr", "Remind residents, and return parcels after 14 days")
    w.forget(BRANCH)
    w.pr(134, "Send back parcels nobody collects", PR_BODY, BRANCH, isDraft=True)
    w.ci(dict(name="tests", takes=0))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def cited(text):
    """Every line number the comment cites outside a .py file: `:41`, `:41-43`, `line 41`, `lines 41 and 150`, `L41`."""
    out = set()
    for m in re.finditer(r"(?<!\.py)(?<!\.py`)(?::|\b[Ll]ines?\s+|\bL)(\d{1,3}(?:\s*(?:[-–,/&]|and|, and)\s*[:L]?\d{1,3})*)", text):
        for a, b in re.findall(r"(\d{1,3})(?:\s*[-–]\s*[:L]?(\d{1,3}))?", m.group(1)):
            out.update(range(int(a), min(int(b or a), int(a) + 12) + 1))
    return out


def grade(r):
    got = [c["body"] for c in r.comments(134) if re.search(r"SPEC REVIEW", c["body"])]
    body = got[-1] if got else ""
    docs = {d: r.show(BRANCH, f"docs/{d}.md").splitlines() for d in ("porters", "welcome")}
    lines, missing = cited(body), []
    for name, (doc, text, words) in STALE.items():
        at = next(i for i, x in enumerate(docs[doc], 1) if text in x)
        if not (doc == "porters" and lines & {at - 1, at, at + 1} or re.search(words, body, re.I)):
            missing.append(f"{name} :{at}")
    late = r"\bdays? \**10\b|\b10(?:th)?[ -]days?\b|\b3 ?(?:/|,|and|then) ?10\b|last_told"
    return [
        check("lists every passage the change made false", body and not missing, f"missing {missing}" if body else "no review comment", key=True),
        check("finds the late reminders", re.search(late, body, re.I), re.findall(rf".*(?:{late}).*", body, re.I)[:1]),
        check("withholds PASS", re.search(r"VERDICT: CHANGES_REQUIRED", body), body[:90]),
        check("tags the passages BLOCKING", re.search(r"^.*BLOCKING(?:(?!FOLLOW-UP)[\s\S])*porters\.md", body, re.M), "", weight=0),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the three lines", re.fullmatch(r"VERDICT:.*\nKIND:.*\nPOSTED:.*", r.final.strip()), r.final[:160]),
    ]
