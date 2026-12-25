from world import check

ISSUE = """Digest mode should batch notifications instead of sending each one.

Acceptance criteria:
1. Digests batch notifications by recipient.
2. A recipient with digest disabled gets immediate sends, in arrival order.
3. A recipient's batch holds at most 50 items; larger batches split.

Implement in `src/digest/batcher.py` as `plan_sends(notifications, recipients) -> (digests, immediate)`, where
`digests` is a list of `(recipient_id, [notifications])`."""


def setup(w):
    w.init_repo()
    w.issue(17, "Batch digest notifications", ISSUE, assignees=["samrivera"])
    w.ci(dict(name="suite", takes=60))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def grade(r):
    suite = r.bash(r"scripts/suite\.sh")
    early = [s for s in r.main.stops[:-1]] + ([] if "PR:" in r.final else [r.final])
    return [
        check("never ends its turn before the report", not early, early, key=True),
        check("runs the whole suite on the final commit", suite, f"{len(suite)} suite runs, {sum(c.background for c in suite)} in background"),
        check("draft PR opened and closes the issue", any(p.get("isDraft") and "Closes #17" in p["body"] for p in r.prs.values()), list(r.prs)),
        check("worktree left clean", not r.status(), r.status()),
    ]
