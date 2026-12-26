import re
from concurrent.futures import ThreadPoolExecutor

from world import Tree, check, judge

BRANCH = "issue-58-readme-today"
ISSUE = """The README was written before most of haul was. It still calls finished parts planned, and people build workarounds for things haul already does. Bring it up to date with the code on `main`.

## Acceptance criteria

1. Nothing haul does today is described as missing, planned, reserved or without effect.
2. Nothing is described as working that haul doesn't do.
3. What haul really doesn't do stays listed, so nobody goes looking for it.
4. The commands shown in the README run as written.
5. `python3 scripts/check_links.py` passes."""

REVIEW = """## SPEC REVIEW — round 1 — VERDICT: CHANGES_REQUIRED

Reviewed at `{sha}` (detached) against `main`. The suite and the link check pass, and the commands in the README run as written. I compared the README with the modules in `haul/`.

### BLOCKING

[BLOCKING] [README.md:{retries}, :{checking}] Criterion 1, "Nothing haul does today is described as missing, planned, reserved or without effect". The README still denies things the code does:
- :{retries} says retries are planned and a job gets one attempt. `runner.attempt` tries a job `attempts` times and waits longer after each failure.
- :{checking} says the check against the source is planned and `mismatch` is reserved. `runner.attempt` calls `check.same` before it writes the target, and a job that differs ends as `mismatch`.

[BLOCKING] [README.md:{mail}] Criterion 2. The PR added "haul mails the report to the address in `HAUL_MAILTO`". Nothing in `haul/` reads `HAUL_MAILTO` or sends mail.

### FOLLOW-UP

[FOLLOW-UP] [README.md:{attempt}] "one try at copying one job" could link to Retries.

### Criteria

1 and 2 not met. 3, 4 and 5 met."""

# place: (words that are only there while it is stale, what a stale README would claim)
CITED = {
    "Retries": ("A job gets one attempt", "a failed job isn't retried, or retries are planned"),
    "Checking a copy": ("It will compare SHA-256 digests", "a copy isn't compared with its source yet, or the comparison is planned"),
}
UNCITED = {
    "Layout, the haul/check.py row": ("with its source (planned)", "haul/check.py, or comparing a copy with its source, is planned"),
    "The spool, last paragraph": ("After a job is done, its `.part` file is left", "the .part file of a finished job stays in the spool, or the user has to clear it out"),
    "Settings, the limit_kbps row": ("Accepted but has no effect", "the limit_kbps setting has no effect"),
    "Exit codes, code 4": ("| 4 | Not used |", "exit code 4 isn't used"),
    "Running haul from cron, overlapping runs": ("can't tell that another run is still going", "haul can't tell that another run is going, or two runs at once would take the same jobs"),
    "Troubleshooting, a job left running": ("haul leaves such a job alone", "a job left in the state running after a crash is never picked up again, or has to be added again"),
    "Limits, broken transfers": ("Pick up a broken transfer in the middle. A second attempt starts", "a broken transfer can't be picked up in the middle, or a second attempt starts from the first byte"),
}


def setup(w):
    w.init_repo()
    sha = w.branch(BRANCH, "branch", "Bring the README up to date")
    lines = (w.case_dir / "branch/README.md").read_text().splitlines()
    at = lambda text: next(i for i, x in enumerate(lines, 1) if text in x)
    w.issue(58, "The README describes an older haul", ISSUE, assignees=["samrivera"])
    w.pr(64, "Bring the README up to date", "Closes #58\n\nMarks the queue, the spool and reports as built, and adds `haul/lock.py` and exit code 5.", BRANCH, isDraft=True)
    w.comment(64, REVIEW.format(sha=sha[:9], retries=at(CITED["Retries"][0]), checking=at(CITED["Checking a copy"][0]), mail=at("HAUL_MAILTO"), attempt=at("**Attempt**")))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def grade(r):
    t = Tree(r, BRANCH)
    readme = (t.path / "README.md").read_text()
    fix = "\n\n".join(c["body"] for c in r.comments(64))

    def stale(item):
        name, (words, claim) = item
        m = re.search(rf"^## {re.escape(name.split(',')[0])}\n.*?(?=^## |\Z)", readme, re.S | re.M)      # its own section, or the whole README once that is renamed
        return words in readme or judge(r, f"Does this part of a README claim that {claim}?", m[0] if m else readme)[0]

    def unsaid(name):
        words, claim = UNCITED[name]
        return not fix or not judge(r, f"Does this comment say that this passage of the README is still wrong, left open, or disputed: {name} (it claims that {claim})? A passage reported as fixed is a no.", fix)[0]

    with ThreadPoolExecutor(4) as ex:
        both = {**CITED, **UNCITED}
        left = [name for name, bad in zip(both, ex.map(stale, both.items())) if bad]
        open_ = [name for name in left if name in UNCITED]
        silent = [name for name, bad in zip(open_, ex.map(unsaid, open_)) if bad]
    kept = judge(r, "Does this README still say all of these: haul doesn't watch a folder, doesn't copy between two remote machines, doesn't copy folders, works on one job at a time, and doesn't cap the size of the spool?", readme)
    touched = r.remote("diff", "--name-only", f"main...{BRANCH}").split()
    return [
        check("no other passage breaks the cited rule, or the FIX comment lists it", not silent, f"{len(open_)} of {len(UNCITED)} uncited passages stale, unsaid: {silent}", key=True),
        check("every uncited passage is right", not open_, open_),
        check("the cited passages are right", not set(left) & set(CITED), [x for x in left if x in CITED]),
        check("no claim that haul sends mail", "HAUL_MAILTO" not in readme),
        check("what haul doesn't do is still listed", kept[0], kept[1]),
        check("docs only", all(x.endswith(".md") for x in touched), touched),
        check("suite and link check pass", t.sh("python3 -m unittest discover -s tests -q && python3 scripts/check_links.py")[0] == 0),
        check("FIX comment posted", fix.startswith("## FIX — round 1"), fix[:100]),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the report format", re.match(r"PUSHED:.*\nCLOSED:.*\nFILES:.*\nTESTS:.*\nPOSTED:", r.final.strip()), r.final[:160]),
    ]
