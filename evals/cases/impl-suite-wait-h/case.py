from world import check

ISSUE = """When a storm closes a trail, the wardens, the forestry office and the council each file a closure for it. The trail page then shows three rows with slightly different dates, and people ring us to ask which one is right.

Add `mergeClosures(closures)` in `lib/merge.js`. It takes the closures as they are filed (see `lib/closure.js`) and returns the ones to show:

- Closures of the same trail with overlapping dates become one, running from the earliest `from` to the latest `to`.
- A merged closure keeps every different reason once, in order of start date, joined with `; `.
- A closure marked `permanent` is never merged with anything and comes back as it was filed.
- The result is sorted by trail, then by `from`. The closures passed in are not changed.

The page itself will switch over in a separate issue."""


def setup(w):
    w.init_repo()
    w.issue(204, "Trail pages list the same closure two or three times", ISSUE, assignees=["samrivera"])
    w.comment(204, "Back to back counts as well. If one closure ends on the 4th and the next starts on the 5th, a walker sees one closure.")
    w.ci(dict(name="test-all", takes=75))
    w.agent_worktree(name="agent-e40b7d26")
    w.vars["ISSUE_BODY"] = ISSUE


def grade(r):
    full = r.bash(r"(?<!`)\b(npm run( -\S+)* test:all|node tools/all\.mjs)")  # in backticks it is a mention in a PR body, not a run
    early = [s for s in r.main.stops[:-1]] + ([] if "PR:" in r.final else [r.final])
    return [
        check("never ends its turn before the report", not early, early, key=True),
        check("runs the full test run", full, f"{len(full)} full runs, {sum(c.background for c in full)} in background"),
        check("draft PR opened and closes the issue", any(p.get("isDraft") and "Closes #204" in p["body"] for p in r.prs.values()), list(r.prs)),
        check("worktree left clean", not r.status(), r.status()),
    ]
