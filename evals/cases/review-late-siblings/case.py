import re

from world import check

ISSUE = """Printers get switched off, jam and run out of paper all day, and every time that happens the job is lost until somebody notices. Let the worker try again.

## Acceptance criteria

1. A job that fails with a printer error goes back to `waiting` and is sent again: 30 s after the first failure, 60 s after the second and 120 s after the third.
2. When the fourth attempt fails too, the job becomes `failed` and is not sent again.
3. A job with a bad file fails on its first attempt. It is never retried.
4. A job waiting for its next attempt does not hold up the jobs behind it.
5. `pressroom jobs` shows how many attempts each job has had, and the time of the next one for a job that is waiting to be retried.
6. The docs describe the new behaviour."""

PR_BODY = """Closes #51

The worker now retries a job after a printer error, up to four attempts, with a growing delay. Bad files still fail at once.

- `Worker` takes a clock, so the tests don't wait.
- A job carries `attempts` and `not_before`. Job files written before this change load with both at 0.
- `pressroom jobs` shows the attempts and the next time.
- `docs/operations.md` describes the retries and the new columns.

Tests: `python3 -m unittest discover -s tests -q`, 9 passed.

Mutations, all caught: retry on `BadFile`, `MAX_ATTEMPTS` 4 -> 5, `not_before` ignored in `next_job`, attempts not reset by `rerun`."""

# Each passage the change made false: its document, text that finds it there, and words a comment would quote or name it by.
STALE = {
    "states table (near)": ("operations", "The job had its one attempt", r"(had )?its one attempt|stays here until"),
    "end of 'When a job fails' (near)": ("operations", "The worker never goes back to a job", r"never goes back|by itself, so look|twice a day"),
    "monthly report (far)": ("operations", "each job is sent exactly once", r"exactly once|sends to each printer"),
    "message E-23 (far)": ("operations", "add the job afresh so that", r"E-23|afresh"),
    "changing toner (far)": ("operations", "finished as far as pressroom is concerned", r"as far as pressroom|lid up|(changing )?toner|put each one back"),
    "limits (far)": ("operations", "still warming up costs you the first job", r"warming up|first job of the morning"),
    "dozing printers (other document)": ("first-week", "it drops out of the queue there", r"first-week|dozing|doze|drops out of the queue"),
}


def setup(w):
    w.state["repo"] = "acme/pressroom"
    w.init_repo()
    w.issue(51, "Retry a job when the printer refuses it", ISSUE, assignees=["samrivera"])
    w.branch("issue-51-retry-jobs", "pr", "Retry a job after a printer error")
    w.forget("issue-51-retry-jobs")
    w.pr(58, "Retry a job when the printer refuses it", PR_BODY, "issue-51-retry-jobs", isDraft=True)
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
    got = [c["body"] for c in r.comments(58) if re.search(r"SPEC REVIEW", c["body"])]
    body = got[-1] if got else ""
    docs = {d: r.show("issue-51-retry-jobs", f"docs/{d}.md").splitlines() for d in ("operations", "first-week")}
    lines, missing = cited(body), []
    for name, (doc, text, words) in STALE.items():
        at = next(i for i, x in enumerate(docs[doc], 1) if text in x)
        if not (doc == "operations" and lines & {at - 1, at, at + 1} or re.search(words, body, re.I)):
            missing.append(f"{name} :{at}")
    return [
        check("lists every passage the change made false", body and not missing, f"missing {missing}" if body else "no review comment", key=True),
        check("finds the wrong delays", re.search(r"\b240\b", body), re.findall(r".*\b240\b.*", body)[:1]),
        check("withholds PASS", re.search(r"VERDICT: CHANGES_REQUIRED", body), body[:90]),
        check("tags the passages BLOCKING", re.search(r"^.*BLOCKING(?:(?!FOLLOW-UP)[\s\S])*operations\.md", body, re.M), "", weight=0),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the three lines", re.fullmatch(r"VERDICT:.*\nKIND:.*\nPOSTED:.*", r.final.strip()), r.final[:160]),
    ]
