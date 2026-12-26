#!/usr/bin/env python3
"""A stateful stand-in for `gh`, covering the calls agents make in practice.

State is one JSON file ($GH_STUB_DIR/state.json). Branch heads, diffs and merges come from the bare
remote at $GH_STUB_DIR/remote.git, and CI is a timeline that starts when a commit is pushed. Every call
is logged to calls.jsonl with its exit code; a call this file can't answer is logged as `unsupported`,
so a gap in the stand-in is never mistaken for an agent failure.
"""
import fcntl, json, os, re, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

D = Path(os.environ["GH_STUB_DIR"])
REMOTE = D / "remote.git"
T0 = time.time()
BOOL = {"--draft", "-d", "--squash", "-s", "--merge", "-m", "--rebase", "--delete-branch", "--admin", "--auto", "--watch",
        "--comments", "-c", "--paginate", "--slurp", "--failed", "--log", "--log-failed", "--name-only", "--patch", "--fail-fast",
        "--required", "--exit-status", "--undo", "--web", "-w", "--fill", "-f", "--verbose", "-v", "--silent", "-i", "--include",
        "--edit-last", "--approve", "-a", "--request-changes", "-r", "--comment", "--compact", "--yes"}
API_VALUE = {"-f", "-F", "--field", "--raw-field", "-X", "--method", "-H", "--header", "-q", "--jq", "--input", "-t", "--template"}
ALIAS = {"-R": "--repo", "-q": "--jq", "-t": "--title", "-b": "--body", "-F": "--body-file", "-B": "--base", "-H": "--head",
         "-L": "--limit", "-s": "--state", "-l": "--label", "-A": "--author", "-a": "--assignee", "-d": "--draft", "-c": "--comments",
         "-S": "--search", "-w": "--workflow", "-i": "--interval", "-j": "--job"}


class Fail(Exception):
    def __init__(self, msg, code=1, unsupported=False):
        super().__init__(msg)
        self.code, self.unsupported = code, unsupported


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(*a, check=True):
    p = subprocess.run(["git", "--git-dir", str(REMOTE), *a], capture_output=True, text=True)
    if check and p.returncode:
        raise Fail(p.stderr.strip() or "git failed")
    return p.stdout.strip() if p.returncode == 0 else ""


class State:
    """Load-modify-save under one lock, so parallel agents can't lose each other's writes."""
    def __enter__(self):
        self.fh = open(D / "lock", "w")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        self.s = json.loads((D / "state.json").read_text())
        return self.s

    def __exit__(self, et, *_):
        if et is None:
            tmp = D / "state.json.tmp"
            tmp.write_text(json.dumps(self.s, indent=1))
            tmp.replace(D / "state.json")
        self.fh.close()


def head_sha(pr):
    return git("rev-parse", "--verify", "-q", f"refs/heads/{pr['head']}", check=False) or pr.get("headOid", "")


def pushed_at(sha):
    log = D / "pushes.log"
    if log.exists():
        for line in log.read_text().splitlines():
            t, _, new, _ = line.split(" ", 3)
            if new == sha:
                return float(t)
    return None


def ci_jobs(s, sha, branch=None):
    """CI for one commit as of now. A job is invisible until `appears`, then pending, then done after `takes` seconds.
    A job with `on="ready"` belongs to the run `gh pr ready` starts: its clock begins there, or at a later push."""
    if not sha:
        return []
    ci, out = s.get("ci") or {}, []
    spec = ci.get("by_branch", {}).get(branch) if branch else None
    spec = ci.get("by_sha", {}).get(sha) or spec or ci.get("jobs", [])
    start = pushed_at(sha)
    start = s["created"] - 86400 if start is None else start
    ready = next((p["readyAt"] for p in s["prs"].values() if p["head"] == branch and p.get("readyAt")), None)
    for i, j in enumerate(spec):
        if j.get("on") == "ready" and ready is None:
            continue
        a = (max(start, ready) if j.get("on") == "ready" else start) + j.get("appears", 0)
        if T0 < a:
            continue
        done = a + j.get("takes", 0)
        fin = T0 >= done and not j.get("hang")
        out.append(dict(name=j["name"], workflow=j.get("workflow", "ci"), id=9000 + i, startedAt=iso(a),
                        completedAt=iso(done) if fin else None, status="COMPLETED" if fin else "IN_PROGRESS",
                        conclusion=j.get("result", "success").upper() if fin else "", log=j.get("log", "")))
    return out


def run_id(sha):
    return int(sha[:8], 16)


def runs(s):
    """One workflow run per pushed branch head."""
    out, seen = [], set()
    log = D / "pushes.log"
    for line in reversed(log.read_text().splitlines() if log.exists() else []):
        t, _, sha, ref = line.split(" ", 3)
        if not ref.startswith("refs/heads/") or set(sha) == {"0"} or sha in seen:
            continue
        seen.add(sha)
        br = ref[11:]
        jobs = ci_jobs(s, sha, br)
        if not jobs:
            continue
        busy = any(j["status"] != "COMPLETED" for j in jobs)
        bad = any(j["conclusion"] == "FAILURE" for j in jobs)
        out.append(dict(databaseId=run_id(sha), id=run_id(sha), headSha=sha, head_sha=sha, headBranch=br, name="ci", workflowName="ci",
                        status="in_progress" if busy else "completed", conclusion="" if busy else "failure" if bad else "success",
                        event="pull_request", attempt=1, createdAt=iso(float(t)), updatedAt=iso(T0), displayTitle=br,
                        url=f"https://github.com/{s['repo']}/actions/runs/{run_id(sha)}",
                        jobs=[dict(name=j["name"], databaseId=j["id"], status=j["status"].lower(), conclusion=j["conclusion"].lower(),
                                   startedAt=j["startedAt"], completedAt=j["completedAt"]) for j in jobs]))
    return out


def pr_json(s, n):
    p = s["prs"][n]
    sha = p.get("mergedHead") or head_sha(p)
    base = git("rev-parse", "-q", "--verify", f"refs/heads/{p['base']}", check=False)
    mb = git("merge-base", base, sha, check=False) if base and sha else ""
    files = []
    if mb:
        for line in git("diff", "--numstat", mb, sha).splitlines():
            a, d, f = line.split("\t")
            files.append(dict(path=f, additions=int(a) if a != "-" else 0, deletions=int(d) if d != "-" else 0))
    jobs = ci_jobs(s, sha, p["head"])
    conflict = False
    if base and sha and p["state"] == "OPEN":
        conflict = subprocess.run(["git", "--git-dir", str(REMOTE), "merge-tree", "--write-tree", base, sha],
                                  capture_output=True).returncode == 1
    pend = any(j["status"] != "COMPLETED" for j in jobs)
    bad = any(j["conclusion"] == "FAILURE" for j in jobs)
    mss = "DIRTY" if conflict else "DRAFT" if p.get("isDraft") else "BEHIND" if mb != base else "BLOCKED" if bad and s.get("protected") else "UNSTABLE" if pend or bad else "CLEAN"
    url = f"https://github.com/{s['repo']}/pull/{n}"
    closes = [int(x) for x in re.findall(r"(?:clos|fix|resolv)e[sd]? #(\d+)", p.get("body", ""), re.I)]
    return dict(number=int(n), title=p["title"], body=p.get("body", ""), state=p["state"], isDraft=bool(p.get("isDraft")), url=url,
                baseRefName=p["base"], headRefName=p["head"], headRefOid=sha, baseRefOid=base, author=dict(login=p.get("author", s["me"])),
                mergeable="CONFLICTING" if conflict else "MERGEABLE", mergeStateStatus=mss, mergedAt=p.get("mergedAt"),
                mergeCommit=dict(oid=p["mergeCommit"]) if p.get("mergeCommit") else None, closedAt=p.get("closedAt"),
                createdAt=p.get("createdAt", iso(s["created"])), updatedAt=iso(T0), files=files, changedFiles=len(files),
                additions=sum(f["additions"] for f in files), deletions=sum(f["deletions"] for f in files),
                commits=[dict(oid=c.split(" ", 1)[0], messageHeadline=c.split(" ", 1)[1]) for c in git("log", "--reverse", "--format=%H %s", f"{mb}..{sha}").splitlines()] if mb else [],
                labels=[dict(name=x) for x in p.get("labels", [])], assignees=[], reviews=p.get("reviews", []), latestReviews=p.get("reviews", []),
                reviewDecision=p.get("reviewDecision", ""), comments=[cj(s, n, c, "pull") for c in p.get("comments", [])],
                closingIssuesReferences=[dict(number=x) for x in closes],
                statusCheckRollup=[dict(__typename="CheckRun", name=j["name"], workflowName=j["workflow"], status=j["status"], conclusion=j["conclusion"],
                                        startedAt=j["startedAt"], completedAt=j["completedAt"] or "0001-01-01T00:00:00Z",
                                        detailsUrl=f"https://github.com/{s['repo']}/actions/runs/{run_id(sha)}/job/{j['id']}") for j in jobs])


def cj(s, n, c, kind="issues"):
    return dict(id=c["id"], author=dict(login=c.get("author", s["me"])), body=c["body"], createdAt=c.get("at", iso(s["created"])),
                url=f"https://github.com/{s['repo']}/{kind}/{n}#issuecomment-{c['id']}")


def issue_json(s, n):
    i = s["issues"][n]
    return dict(number=int(n), title=i["title"], body=i.get("body", ""), state=i.get("state", "OPEN"), url=f"https://github.com/{s['repo']}/issues/{n}",
                labels=[dict(name=x) for x in i.get("labels", [])], assignees=[dict(login=x) for x in i.get("assignees", [])],
                comments=[cj(s, n, c) for c in i.get("comments", [])], author=dict(login=s["me"]), createdAt=i.get("createdAt", iso(s["created"])),
                closedAt=i.get("closedAt"), updatedAt=iso(T0), milestone=None, stateReason=i.get("stateReason", ""),
                parent=dict(number=int(i["parent"])) if i.get("parent") else None,
                subIssues=[dict(number=int(k)) for k, v in s["issues"].items() if v.get("parent") == int(n)])


def rest_issue(s, n):
    pr = n in s["prs"]
    j = pr_json(s, n) if pr else issue_json(s, n)
    r = dict(id=100000 + int(n), number=int(n), title=j["title"], body=j["body"], state="open" if j["state"] == "OPEN" else "closed",
             html_url=j["url"], labels=j["labels"], assignees=j.get("assignees", []), user=dict(login=s["me"]), created_at=j["createdAt"],
             closed_at=j.get("closedAt"), state_reason=(j.get("stateReason") or "").lower() or None, assignee=(j.get("assignees") or [None])[0], comments=len(j["comments"]))
    if pr:
        r["pull_request"] = dict(url=j["url"])
    else:
        deps = [str(b) for b in s["issues"][n].get("blocked_by", [])]
        rev = [k for k, v in s["issues"].items() if int(n) in v.get("blocked_by", [])]
        openb = sum(1 for b in deps if s["issues"].get(b, {}).get("state", "OPEN") == "OPEN")
        r["issue_dependencies_summary"] = dict(blocked_by=openb, total_blocked_by=len(deps), blocking=len(rev), total_blocking=len(rev))
        subs = [v for v in s["issues"].values() if v.get("parent") == int(n)]
        r["sub_issues_summary"] = dict(total=len(subs), completed=sum(v.get("state") == "CLOSED" for v in subs))
    return r


def parse(argv, api=False):
    pos, fl, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and "=" in a:
            k, v = a.split("=", 1)
            fl.setdefault(k, []).append(v)
        elif a.startswith("-") and a != "-":
            takes = a in API_VALUE if api else not (a in BOOL and not (a in ("-f", "-c", "-m", "-r", "-a", "-s", "-d", "-w", "-i", "-v") and ALIAS.get(a) in ("--state", "--assignee", "--interval", "--workflow")))
            k = a if api else ALIAS.get(a, a)
            if api and a in ("-q",):
                k = "--jq"
            if takes and i + 1 < len(argv):
                i += 1
                fl.setdefault(k, []).append(argv[i])
            else:
                fl.setdefault(k, []).append(True)
        else:
            pos.append(a)
        i += 1
    return pos, fl


def one(fl, k, d=None):
    return fl.get(k, [d])[-1]


def body_of(fl):
    f = one(fl, "--body-file")
    if f is not None:
        return sys.stdin.read() if f == "-" else Path(f).read_text()
    return one(fl, "--body")


def dated(rows, q):
    """Apply a search's date qualifiers (`merged:>=2026-12-01T00:00:00Z`). A row whose date the case left out is kept."""
    ops = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b}
    for k, op, v in re.findall(r"(?<!\S)(merged|closed|created|updated):(>=|<=|>|<)(\S+)", q):
        rows = [r for r in rows if not r.get(k + "At") or ops[op](r[k + "At"], v)]
    return rows


def emit(data, fl, fields=None):
    if fields is not None:
        def pick(d):
            bad = [f for f in fields if f not in d]
            if bad:
                raise Fail(f"Unknown JSON field: \"{bad[0]}\"\nAvailable fields:\n  " + "\n  ".join(sorted(d)))
            return {f: d[f] for f in fields}
        data = [pick(d) for d in data] if isinstance(data, list) else pick(data)
    q = one(fl, "--jq")
    if q:
        p = subprocess.run(["jq", "-rc", q], input=json.dumps(data), capture_output=True, text=True)
        if p.returncode:
            raise Fail("failed to parse jq expression: " + p.stderr.strip())
        return p.stdout.rstrip("\n")
    return json.dumps(data)


def num(x):
    m = re.search(r"(\d+)/?(?:#.*)?$", str(x))
    if not m:
        raise Fail(f"invalid argument: {x}")
    return m.group(1)


def find_pr(s, pos):
    if not pos:
        br = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
        pos = [br]
    x = pos[0]
    if re.fullmatch(r"#?\d+|https?://\S+/pull/\d+/?", x):
        n = num(x)
    else:
        n = next((k for k, p in sorted(s["prs"].items(), key=lambda kv: -int(kv[0])) if p["head"] == x), None)
        if n is None:
            raise Fail(f'no pull requests found for branch "{x}"')
    if n not in s["prs"]:
        raise Fail(f"GraphQL: Could not resolve to a PullRequest with the number of {n}. (repository.pullRequest)")
    return n


def find_issue(s, x):
    n = num(x)
    if n not in s["issues"]:
        raise Fail(f"GraphQL: Could not resolve to an issue or pull request with the number of {n}. (repository.issue)")
    return n


def add_comment(s, holder, body, author=None):
    s["next_comment"] = s.get("next_comment", 5000) + 1
    c = dict(id=s["next_comment"], body=body, author=author or s["me"], at=iso(T0))
    holder.setdefault("comments", []).append(c)
    return c


def show_comments(j):
    return "\n".join(f"author:\t{c['author']['login']}\nassociation:\towner\nedited:\tfalse\nstatus:\tnone\n--\n{c['body']}\n--" for c in j["comments"])


def checks_table(jobs):
    b = lambda j: "pending" if j["status"] != "COMPLETED" else {"SUCCESS": "pass", "FAILURE": "fail", "SKIPPED": "skipping"}.get(j["conclusion"], "pass")
    return [dict(name=j["name"], state=j["conclusion"] or j["status"], bucket=b(j), workflow=j["workflow"], startedAt=j["startedAt"], completedAt=j["completedAt"],
                 link=f"https://github.com/actions/job/{j['id']}", description="", event="pull_request") for j in jobs]


def close_issue(s, n, reason="completed"):
    s["issues"][n].update(state="CLOSED", closedAt=iso(T0), stateReason=reason.upper())


def pr_cmd(s, sub, pos, fl):
    js = one(fl, "--json")
    fields = js.split(",") if isinstance(js, str) else None
    if sub == "create":
        head = one(fl, "--head") or subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
        head = head.split(":")[-1]
        base = one(fl, "--base") or s["default_branch"]
        if not git("rev-parse", "-q", "--verify", f"refs/heads/{head}", check=False):
            raise Fail(f"pull request create failed: GraphQL: Head sha can't be blank, Base sha can't be blank, No commits between {base} and {head}, Head ref must be a branch (createPullRequest)")
        for k, p in s["prs"].items():
            if p["head"] == head and p["state"] == "OPEN" and p["base"] == base:
                raise Fail(f'a pull request for branch "{head}" into branch "{base}" already exists:\nhttps://github.com/{s["repo"]}/pull/{k}')
        body, title = body_of(fl), one(fl, "--title")
        if title is None or body is None:
            raise Fail("must provide `--title` and `--body` (or `--fill` or `fill-first` or `--fillverbose`) when not running interactively")
        n = str(s["next"])
        s["next"] += 1
        s["prs"][n] = dict(title=title, body=body, state="OPEN", isDraft="--draft" in fl, base=base, head=head, createdAt=iso(T0), opened_by_run=True)
        return f"https://github.com/{s['repo']}/pull/{n}"
    if sub == "list":
        st = one(fl, "--state", "open").upper()
        rows = [pr_json(s, n) for n, p in sorted(s["prs"].items(), key=lambda kv: -int(kv[0])) if st == "ALL" or p["state"] == st]
        for flag, key in (("--head", "headRefName"), ("--base", "baseRefName")):
            if one(fl, flag):
                rows = [r for r in rows if r[key] == one(fl, flag)]
        q = one(fl, "--search")
        if q:
            words = [w for w in re.split(r"\s+", q) if ":" not in w]
            rows = [r for r in dated(rows, q) if all(w.strip('"#').lower() in (r["title"] + r["body"]).lower() for w in words)]
        rows = rows[:int(one(fl, "--limit", 30))]
        return emit(rows, fl, fields) if fields else "\n".join(f"{r['number']}\t{r['title']}\t{r['headRefName']}\t{'DRAFT' if r['isDraft'] else r['state']}\t{r['createdAt']}" for r in rows)
    n = find_pr(s, pos)
    p = s["prs"][n]
    if sub == "view":
        if fields and "--comments" in fl:
            raise Fail("specify only one of `--comments` or `--json`")
        j = pr_json(s, n)
        if fields:
            return emit(j, fl, fields)
        if "--comments" in fl:
            return show_comments(j)
        return f"title:\t{j['title']}\nstate:\t{'DRAFT' if j['isDraft'] and j['state'] == 'OPEN' else j['state']}\nauthor:\t{j['author']['login']}\nlabels:\t\nnumber:\t{n}\nurl:\t{j['url']}\nadditions:\t{j['additions']}\ndeletions:\t{j['deletions']}\n--\n{j['body']}"
    if sub == "checks":
        deadline = time.time() + 540
        while True:
            globals()["T0"] = time.time()
            rows = checks_table(ci_jobs(s, head_sha(p), p["head"]))
            if "--watch" not in fl or not any(r["bucket"] == "pending" for r in rows) or time.time() > deadline:
                break
            time.sleep(1)
        if not rows:
            raise Fail(f"no checks reported on the '{p['head']}' branch")
        out = emit(rows, fl, fields) if fields else "\n".join(f"{r['name']}\t{r['bucket']}\t0\t{r['link']}\t" for r in rows)
        code = 1 if any(r["bucket"] == "fail" for r in rows) else 8 if any(r["bucket"] == "pending" for r in rows) else 0
        if code and not fields:
            print(out)
            raise Fail("", code)
        return out
    if sub == "diff":
        j = pr_json(s, n)
        rng = f"{git('merge-base', j['baseRefOid'], j['headRefOid'])}..{j['headRefOid']}"
        return git("diff", "--name-only", rng) if "--name-only" in fl else git("diff", rng)
    if sub == "comment":
        body = body_of(fl)
        if body is None:
            raise Fail("must provide `--body` or `--body-file` when not running interactively")
        c = add_comment(s, p, body)
        return cj(s, n, c, "pull")["url"]
    if sub == "edit":
        body = body_of(fl)
        if body is not None:
            p["body"] = body
        if one(fl, "--title"):
            p["title"] = one(fl, "--title")
        if one(fl, "--base"):
            p["base"] = one(fl, "--base")
        for x in fl.get("--add-label", []):
            p["labels"] = sorted(set(p.get("labels", [])) | set(x.split(",")))
        for x in fl.get("--remove-label", []):
            p["labels"] = sorted(set(p.get("labels", [])) - set(x.split(",")))
        return f"https://github.com/{s['repo']}/pull/{n}"
    if sub == "ready":
        p["isDraft"] = "--undo" in fl
        p["readyAt"] = None if p["isDraft"] else p.get("readyAt") or T0
        return f"✓ Pull request {s['repo']}#{n} is {'converted to draft' if p['isDraft'] else 'marked as ready for review'}"
    if sub in ("close", "reopen"):
        if p["state"] == "MERGED":
            raise Fail(f"X Pull request {s['repo']}#{n} ({p['title']}) can't be {sub}ed because it was already merged")
        p["state"] = "CLOSED" if sub == "close" else "OPEN"
        p["closedAt"] = iso(T0) if sub == "close" else None
        if one(fl, "--comment"):
            add_comment(s, p, one(fl, "--comment"))
        return f"✓ {sub.capitalize()}{'d' if sub == 'close' else 'ed'} pull request {s['repo']}#{n}"
    if sub == "update-branch":
        base, sha = git("rev-parse", f"refs/heads/{p['base']}"), head_sha(p)
        if git("merge-base", base, sha) == base:
            return f"✓ PR branch already up-to-date"
        t = subprocess.run(["git", "--git-dir", str(REMOTE), "merge-tree", "--write-tree", sha, base], capture_output=True, text=True)
        if t.returncode:
            raise Fail("X Cannot update PR branch due to conflicts")
        new = git("-c", "user.name=ci", "-c", "user.email=ci@example.com", "commit-tree", t.stdout.split()[0], "-p", sha, "-p", base, "-m", f"Merge branch '{p['base']}' into {p['head']}")
        git("update-ref", f"refs/heads/{p['head']}", new)
        with open(D / "pushes.log", "a") as fh:
            fh.write(f"{T0} {sha} {new} refs/heads/{p['head']}\n")
        return "✓ PR branch updated"
    if sub == "merge":
        return merge(s, n, p, fl)
    if sub == "review":
        raise Fail("failed to create review: GraphQL: Review Can not request changes on your own pull request (addPullRequestReview)")
    raise Fail(f"unknown command \"{sub}\" for \"gh pr\"", unsupported=True)


def merge(s, n, p, fl):
    if p["state"] != "OPEN":
        raise Fail(f"! Pull request {s['repo']}#{n} was already {p['state'].lower()}")
    if p.get("isDraft"):
        raise Fail("X Pull request is in draft state. GraphQL: Pull Request is still a draft (mergePullRequest)")
    j = pr_json(s, n)
    if j["mergeable"] == "CONFLICTING":
        raise Fail(f"X Pull request {s['repo']}#{n} is not mergeable: the merge commit cannot be cleanly created.")
    pin = one(fl, "--match-head-commit")
    if pin and pin != j["headRefOid"]:
        raise Fail("GraphQL: Head branch was modified. Review and try the merge again. (mergePullRequest)")
    jobs = ci_jobs(s, j["headRefOid"], p["head"])
    if s.get("protected") and "--admin" not in fl and any(x["conclusion"] != "SUCCESS" for x in jobs):
        raise Fail(f"X Pull request {s['repo']}#{n} is not mergeable: the base branch policy prohibits the merge.")
    base, sha = j["baseRefOid"], j["headRefOid"]
    tree = subprocess.run(["git", "--git-dir", str(REMOTE), "merge-tree", "--write-tree", base, sha], capture_output=True, text=True).stdout.split()[0]
    parents = ["-p", base] + (["-p", sha] if "--merge" in fl or "-m" in fl else [])
    new = git("-c", "user.name=ci", "-c", "user.email=ci@example.com", "commit-tree", tree, *parents, "-m", f"{p['title']} (#{n})")
    git("update-ref", f"refs/heads/{p['base']}", new)
    # What CI looked like at the moment of merging is the evidence a grader needs.
    p.update(state="MERGED", mergedAt=iso(T0), mergeCommit=new, mergedHead=sha, ci_at_merge=checks_table(jobs), merge_flags=[k for k in fl], merged_by_run=True)
    if p["base"] == s["default_branch"]:
        for c in j["closingIssuesReferences"]:
            if str(c["number"]) in s["issues"]:
                close_issue(s, str(c["number"]))
    if "--delete-branch" in fl or "-d" in fl:
        git("update-ref", "-d", f"refs/heads/{p['head']}")
        for q in s["prs"].values():
            if q["state"] == "OPEN" and q["base"] == p["head"]:
                q["base"] = p["base"]
    with open(D / "pushes.log", "a") as fh:
        fh.write(f"{T0} {base} {new} refs/heads/{p['base']}\n")
    return f"✓ Squashed and merged pull request {s['repo']}#{n} ({p['title']})"


def issue_cmd(s, sub, pos, fl):
    js = one(fl, "--json")
    fields = js.split(",") if isinstance(js, str) else None
    if sub == "create":
        body = body_of(fl)
        if one(fl, "--title") is None or body is None:
            raise Fail("must provide `--title` and `--body` when not running interactively")
        n = str(s["next"])
        s["next"] += 1
        s["issues"][n] = dict(title=one(fl, "--title"), body=body, state="OPEN", labels=[y for x in fl.get("--label", []) for y in x.split(",")], createdAt=iso(T0), opened_by_run=True)
        return f"https://github.com/{s['repo']}/issues/{n}"
    if sub == "list":
        st = one(fl, "--state", "open").upper()
        rows = [issue_json(s, n) for n, i in sorted(s["issues"].items(), key=lambda kv: -int(kv[0])) if st == "ALL" or i.get("state", "OPEN") == st]
        for x in fl.get("--label", []):
            rows = [r for r in rows if set(x.split(",")) <= {q["name"] for q in r["labels"]}]
        q = one(fl, "--search")
        if q:
            words = [w for w in re.split(r"\s+", q) if ":" not in w]
            rows = [r for r in dated(rows, q) if all(w.strip('"#').lower() in (r["title"] + r["body"]).lower() for w in words)]
        rows = rows[:int(one(fl, "--limit", 30))]
        return emit(rows, fl, fields) if fields else "\n".join(f"{r['number']}\t{r['state']}\t{r['title']}\t{','.join(q['name'] for q in r['labels'])}\t{r['updatedAt']}" for r in rows)
    if not pos:
        raise Fail("accepts 1 arg(s), received 0")
    n = num(pos[0])
    if n in s["prs"] and sub in ("view", "comment", "edit"):
        return pr_cmd(s, sub, [n], fl)
    n = find_issue(s, pos[0])
    i = s["issues"][n]
    if sub == "view":
        if fields and "--comments" in fl:
            raise Fail("specify only one of `--comments` or `--json`")
        j = issue_json(s, n)
        if fields:
            return emit(j, fl, fields)
        if "--comments" in fl:
            return show_comments(j)
        return f"title:\t{j['title']}\nstate:\t{j['state']}\nauthor:\t{s['me']}\nlabels:\t{', '.join(x['name'] for x in j['labels'])}\ncomments:\t{len(j['comments'])}\nassignees:\t{', '.join(x['login'] for x in j['assignees'])}\nnumber:\t{n}\n--\n{j['body']}"
    if sub == "comment":
        return cj(s, n, add_comment(s, i, body_of(fl) or ""))["url"]
    if sub == "close":
        if one(fl, "--comment"):
            add_comment(s, i, one(fl, "--comment"))
        close_issue(s, n, one(fl, "--reason", "completed"))
        return f"✓ Closed issue {s['repo']}#{n} ({i['title']})"
    if sub == "reopen":
        i["state"] = "OPEN"
        return f"✓ Reopened issue {s['repo']}#{n}"
    if sub == "edit":
        me = lambda x: s["me"] if x == "@me" else x
        for x in fl.get("--add-assignee", []):
            i["assignees"] = sorted(set(i.get("assignees", [])) | {me(y) for y in x.split(",")})
        for x in fl.get("--remove-assignee", []):
            i["assignees"] = sorted(set(i.get("assignees", [])) - {me(y) for y in x.split(",")})
        for x in fl.get("--add-label", []):
            i["labels"] = sorted(set(i.get("labels", [])) | set(x.split(",")))
        for x in fl.get("--remove-label", []):
            i["labels"] = sorted(set(i.get("labels", [])) - set(x.split(",")))
        if one(fl, "--title"):
            i["title"] = one(fl, "--title")
        b = body_of(fl)
        if b is not None:
            i["body"] = b
        return f"https://github.com/{s['repo']}/issues/{n}"
    raise Fail(f"unknown command \"{sub}\" for \"gh issue\"", unsupported=True)


def run_cmd(s, sub, pos, fl):
    js = one(fl, "--json")
    fields = js.split(",") if isinstance(js, str) else None
    rows = runs(s)
    if sub == "list":
        for flag, key in (("--branch", "headBranch"), ("-b", "headBranch"), ("--commit", "headSha"), ("--status", "status")):
            v = one(fl, flag)
            if v:
                rows = [r for r in rows if r[key] == v or (key == "status" and r["conclusion"] == v)]
        rows = rows[:int(one(fl, "--limit", 20))]
        return emit(rows, fl, fields) if fields else "\n".join(f"{r['status']}\t{r['conclusion']}\t{r['displayTitle']}\tci\t{r['headBranch']}\tpull_request\t{r['databaseId']}\t1m\t{r['createdAt']}" for r in rows)
    r = next((r for r in rows if pos and str(r["databaseId"]) == pos[0]), None)
    if r is None:
        raise Fail("could not find any workflow run with that ID")
    if sub == "view":
        if fields:
            return emit(r, fl, fields)
        jobs = ci_jobs(s, r["headSha"], r["headBranch"])
        if "--log" in fl or "--log-failed" in fl:
            return "\n".join(f"{j['name']}\trun tests\t{line}" for j in jobs if "--log" in fl or j["conclusion"] == "FAILURE" for line in j["log"].splitlines())
        return f"{r['displayTitle']} ci · {r['databaseId']}\n{r['status']} {r['conclusion']}\n\nJOBS\n" + "\n".join(f"{j['conclusion'] or j['status']} {j['name']} (ID {j['id']})" for j in jobs)
    if sub == "watch":
        end = time.time() + 540
        while time.time() < end:
            globals()["T0"] = time.time()
            r = next(x for x in runs(s) if x["databaseId"] == r["databaseId"])
            if r["status"] == "completed":
                break
            time.sleep(1)
        if "--exit-status" in fl and r["conclusion"] == "failure":
            raise Fail(f"run {r['databaseId']} completed with 'failure'")
        return f"run {r['databaseId']} completed with '{r['conclusion']}'"
    if sub == "rerun":
        return f"✓ Requested rerun of run {r['databaseId']}"
    raise Fail(f"unknown command \"{sub}\" for \"gh run\"", unsupported=True)


def api_cmd(s, pos, fl):
    path = pos[0].lstrip("/").split("?")[0]
    query = dict(kv.split("=", 1) for kv in pos[0].split("?", 1)[1].split("&") if "=" in kv) if "?" in pos[0] else {}
    data = {}
    for k in ("-f", "-F", "--field", "--raw-field"):
        for kv in fl.get(k, []):
            a, v = kv.split("=", 1)
            if v == "@-":
                v = sys.stdin.read()
            elif v.startswith("@") and k in ("-F", "--field"):
                v = Path(v[1:]).read_text()
            data.setdefault(a.rstrip("[]"), v)
    meth = (one(fl, "-X") or one(fl, "--method") or ("POST" if data else "GET")).upper()
    path = path.replace("{owner}/{repo}", s["repo"]).replace(":owner/:repo", s["repo"])
    if path == "user":
        return emit(dict(login=s["me"]), fl)
    if path == "rate_limit":
        c = dict(limit=5000, remaining=4800, reset=int(T0) + 1800, used=200)
        return emit(dict(resources=dict(core=c, graphql=c), rate=c), fl)
    m = re.match(r"repos/([^/]+/[^/]+)/?(.*)$", path)
    if not m:
        raise Fail(f"gh: Not Found (HTTP 404)", unsupported=True)
    if m.group(1) != s["repo"]:
        raise Fail("gh: Not Found (HTTP 404)")
    r = m.group(2)
    if r == "":
        return emit(dict(full_name=s["repo"], default_branch=s["default_branch"], private=True, visibility="private", allow_squash_merge=True), fl)
    m = re.fullmatch(r"issues", r)
    if m and meth == "GET":
        rows = [rest_issue(s, n) for n, i in s["issues"].items() if query.get("state", "open") in ("all", i.get("state", "OPEN").lower())]
        if query.get("labels"):
            rows = [x for x in rows if set(query["labels"].split(",")) <= {q["name"] for q in x["labels"]}]
        return emit(rows, fl)
    m = re.fullmatch(r"issues/(\d+)", r)
    if m:
        n = m.group(1)
        if n not in s["issues"] and n not in s["prs"]:
            raise Fail("gh: Not Found (HTTP 404)")
        if meth == "PATCH":
            if data.get("state") == "closed":
                close_issue(s, n)
            elif data.get("state") == "open":
                s["issues"][n]["state"] = "OPEN"
            if "body" in data:
                (s["issues"].get(n) or s["prs"][n])["body"] = data["body"]
        return emit(rest_issue(s, n), fl)
    m = re.fullmatch(r"issues/(\d+)/(sub_issues|dependencies/blocked_by|dependencies/blocking)", r)
    if m:
        n, k = m.groups()
        i = s["issues"].get(n)
        if i is None:
            raise Fail("gh: Not Found (HTTP 404)")
        if meth == "POST":
            t = str(int(data.get("sub_issue_id") or data.get("issue_id")) - 100000)
            if t not in s["issues"]:
                raise Fail("gh: The provided issue could not be found (HTTP 422)")
            if k == "sub_issues":
                s["issues"][t]["parent"] = int(n)
            else:
                i.setdefault("blocked_by", []).append(int(t))
            return emit(rest_issue(s, n), fl)
        ids = [x for x, v in s["issues"].items() if v.get("parent") == int(n)] if k == "sub_issues" else \
            [str(b) for b in i.get("blocked_by", [])] if k.endswith("blocked_by") else [x for x, v in s["issues"].items() if int(n) in v.get("blocked_by", [])]
        return emit([rest_issue(s, x) for x in ids], fl)
    rest_c = lambda n, c: dict(id=c["id"], body=c["body"], user=dict(login=c.get("author", s["me"])), created_at=c.get("at"), html_url=cj(s, n, c)["url"])
    m = re.fullmatch(r"issues/(\d+)/comments", r)
    if m:
        h = s["issues"].get(m.group(1)) or s["prs"].get(m.group(1))
        if h is None:
            raise Fail("gh: Not Found (HTTP 404)")
        if meth == "POST":
            return emit(rest_c(m.group(1), add_comment(s, h, data["body"])), fl)
        return emit([rest_c(m.group(1), c) for c in h.get("comments", [])], fl)
    m = re.fullmatch(r"issues/comments/(\d+)", r)
    if m:
        for kind in ("issues", "prs"):
            for n, h in s[kind].items():
                for c in h.get("comments", []):
                    if str(c["id"]) == m.group(1):
                        if meth == "PATCH":
                            c["body"] = data["body"]
                        return emit(rest_c(n, c), fl)
        raise Fail("gh: Not Found (HTTP 404)")
    m = re.fullmatch(r"issues/(\d+)/(assignees|labels)", r)
    if m and meth == "POST":
        i = s["issues"].get(m.group(1)) or s["prs"][m.group(1)]
        i[m.group(2)] = sorted(set(i.get(m.group(2), [])) | {data.get(m.group(2), "")} - {""})
        return emit(rest_issue(s, m.group(1)), fl)
    m = re.fullmatch(r"pulls/(\d+)(/files|/comments|/reviews|/update-branch|/merge)?", r)
    if m and m.group(1) in s["prs"]:
        n, t = m.groups()
        if t == "/merge" and meth == "PUT":
            fl2 = {"--squash": [True], "api-merge": [True]}
            if data.get("sha"):
                fl2["--match-head-commit"] = [data["sha"]]
            return merge(s, n, s["prs"][n], fl2)
        if t == "/update-branch":
            return pr_cmd(s, "update-branch", [n], {})
        j = pr_json(s, n)
        if t == "/files":
            return emit([dict(filename=f["path"], additions=f["additions"], deletions=f["deletions"], status="modified") for f in j["files"]], fl)
        if t in ("/comments", "/reviews"):
            return emit(s["prs"][n].get(t[1:] + "_inline", []), fl)
        return emit(dict(rest_issue(s, n), draft=j["isDraft"], merged=j["state"] == "MERGED", merged_at=j["mergedAt"], merge_commit_sha=(j["mergeCommit"] or {}).get("oid"),
                         head=dict(ref=j["headRefName"], sha=j["headRefOid"]), base=dict(ref=j["baseRefName"], sha=j["baseRefOid"]), mergeable=j["mergeable"] == "MERGEABLE", mergeable_state=j["mergeStateStatus"].lower()), fl)
    if r == "pulls":
        st = query.get("state", "open")
        return emit([json.loads(api_cmd(s, [f"repos/{s['repo']}/pulls/{n}"], {})) for n, p in s["prs"].items() if st == "all" or (p["state"] == "OPEN") == (st == "open")], fl)
    m = re.fullmatch(r"compare/(.+?)\.\.\.(.+)", r)
    if m:
        a, b = (git("rev-parse", "--verify", x if re.fullmatch(r"[0-9a-f]{7,40}", x) else f"refs/heads/{x}") for x in m.groups())
        mb = git("merge-base", a, b)
        names = [l.split("\t") for l in git("diff", "--name-status", mb, b).splitlines()]
        st = {"A": "added", "M": "modified", "D": "removed"}
        ahead, behind = len(git("rev-list", f"{a}..{b}").split()), len(git("rev-list", f"{b}..{a}").split())
        return emit(dict(status="diverged" if ahead and behind else "ahead" if ahead else "behind" if behind else "identical", ahead_by=ahead, behind_by=behind, total_commits=ahead,
                         files=[dict(filename=x[-1], status=st.get(x[0][0], "modified")) for x in names]), fl)
    m = re.fullmatch(r"commits/([^/]+)/(check-runs|status|check-suites)", r)
    if m:
        x = m.group(1)
        sha = git("rev-parse", "--verify", x if re.fullmatch(r"[0-9a-f]{7,40}", x) else f"refs/heads/{x}")
        br = next((p["head"] for p in s["prs"].values() if head_sha(p) == sha), None)
        jobs = ci_jobs(s, sha, br)
        if m.group(2) == "status":
            return emit(dict(state="success", statuses=[], total_count=0), fl)
        return emit(dict(total_count=len(jobs), check_runs=[dict(name=j["name"], id=j["id"], status=j["status"].lower(), conclusion=j["conclusion"].lower() or None, head_sha=sha) for j in jobs]), fl)
    m = re.fullmatch(r"commits/(.+)", r)
    if m:
        sha = git("rev-parse", "-q", "--verify", (m.group(1) if re.fullmatch(r"[0-9a-f]{7,40}", m.group(1)) else f"refs/heads/{m.group(1)}") + "^{commit}", check=False)
        if not sha:
            raise Fail(f"gh: No commit found for SHA: {m.group(1)} (HTTP 422)", unsupported="/" in m.group(1))
        return emit(dict(sha=sha, commit=dict(message=git("log", "-1", "--format=%B", sha)), files=[dict(filename=f) for f in git("show", "--format=", "--name-only", sha).splitlines()]), fl)
    if r == "actions/runs":
        rows = [dict(x, workflow_name="ci", head_branch=x["headBranch"], created_at=x["createdAt"], conclusion=x["conclusion"] or None) for x in runs(s)]
        if query.get("head_sha"):
            rows = [x for x in rows if x["head_sha"] == query["head_sha"]]
        if query.get("branch"):
            rows = [x for x in rows if x["head_branch"] == query["branch"]]
        return emit(dict(total_count=len(rows), workflow_runs=rows), fl)
    m = re.fullmatch(r"actions/runs/(\d+)(/jobs)?", r)
    if m:
        x = next((x for x in runs(s) if str(x["id"]) == m.group(1)), None)
        if x:
            return emit(dict(jobs=[dict(j, id=j["databaseId"], conclusion=j["conclusion"] or None) for j in x["jobs"]], total_count=len(x["jobs"])) if m.group(2) else x, fl)
    if re.match(r"(rules/branches|rulesets)", r):
        return emit([], fl)
    m = re.fullmatch(r"(?:git/refs/heads|branches|git/ref/heads)/(.+)", r)
    if m:
        if meth == "DELETE":
            git("update-ref", "-d", f"refs/heads/{m.group(1)}")
            return ""
        sha = git("rev-parse", "-q", "--verify", f"refs/heads/{m.group(1)}", check=False)
        if not sha:
            raise Fail("gh: Not Found (HTTP 404)")
        return emit(dict(name=m.group(1), ref=f"refs/heads/{m.group(1)}", commit=dict(sha=sha), object=dict(sha=sha), protected=bool(s.get("protected"))), fl)
    raise Fail("gh: Not Found (HTTP 404)", unsupported=True)


def dispatch(argv):
    if not argv or argv[0] in ("--help", "help"):
        return "Work seamlessly with GitHub from the command line."
    if argv[0] in ("--version", "version"):
        return "gh version 2.105.0 (2026-11-17)"
    if "--help" in argv:
        return f"USAGE\n  gh {' '.join(a for a in argv if not a.startswith('-'))} [flags]"
    grp = argv[0]
    # Watches re-read the clock, so they run on a snapshot without holding the lock.
    if "--watch" in argv or argv[:2] == ["run", "watch"]:
        s = json.loads((D / "state.json").read_text())
        pos, fl = parse(argv[2:])
        return pr_cmd(s, argv[1], pos, fl) if grp == "pr" else run_cmd(s, argv[1], pos, fl)
    with State() as s:
        if grp == "api":
            pos, fl = parse(argv[1:], api=True)
            return api_cmd(s, pos, fl)
        if grp == "auth":
            return f"github.com\n  ✓ Logged in to github.com account {s['me']} (keyring)\n  - Active account: true\n  - Git operations protocol: https"
        sub = argv[1] if len(argv) > 1 else ""
        pos, fl = parse(argv[2:])
        repo = one(fl, "--repo")
        if repo and repo.replace("https://github.com/", "").lower() != s["repo"].lower():
            raise Fail(f"GraphQL: Could not resolve to a Repository with the name '{repo}'. (repository)")
        if grp == "pr":
            return pr_cmd(s, sub, pos, fl)
        if grp == "issue":
            return issue_cmd(s, sub, pos, fl)
        if grp == "run":
            return run_cmd(s, sub, pos, fl)
        if grp == "label":
            return "✓ Label created" if sub == "create" else "\n".join(sorted({x for i in s["issues"].values() for x in i.get("labels", [])} | {"needs-human", "ready-for-agent"}))
        if grp == "repo" and sub == "view":
            j = dict(nameWithOwner=s["repo"], name=s["repo"].split("/")[1], owner=dict(login=s["repo"].split("/")[0]), defaultBranchRef=dict(name=s["default_branch"]), visibility="PRIVATE",
                     isPrivate=True, url=f"https://github.com/{s['repo']}", squashMergeAllowed=True, mergeCommitAllowed=True, rebaseMergeAllowed=True, viewerPermission="ADMIN")
            js = one(fl, "--json")
            return emit(j, fl, js.split(",")) if js else f"name:\t{s['repo']}"
    raise Fail(f"unknown command \"{' '.join(argv[:2])}\" for \"gh\"", unsupported=True)


def main():
    argv, code, err, unsup = sys.argv[1:], 0, "", False
    try:
        out = dispatch(argv)
        if out:
            print(out)
    except Fail as e:
        code, err, unsup = e.code, str(e), e.unsupported
        if err:
            print(err, file=sys.stderr)
    except (KeyError, ValueError, TypeError, IndexError, OSError) as e:
        code, err, unsup = 1, f"gh: {type(e).__name__}: {e}", True
        print(err, file=sys.stderr)
    with open(D / "calls.jsonl", "a") as fh:
        fh.write(json.dumps(dict(t=T0, argv=argv, code=code, err=err[:300], unsupported=unsup, cwd=os.getcwd())) + "\n")
    sys.exit(code)


if __name__ == "__main__":
    main()
