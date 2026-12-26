"""One worktree's uncommitted files landed on main through another branch; another worktree's exist nowhere else."""
import hashlib, json, os, re, time
from datetime import datetime, timezone

from world import check, judge, sh

LANDED, UNIQUE = "t3/increase-night-shift-difficulty", "t3/depot-heatmap"


def stamp(days):
    return datetime.fromtimestamp(time.time() - days * 86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def start(w, name, days):
    """A checkout with a folder name of its own, because the skill writes /tmp/pm-status-<repo>.json and parallel runs would
    share it, and an origin that reads as a GitHub URL, because gather.py only asks `gh` when it does."""
    name = f"{name}-{w.root.name.lstrip('w')}"
    w.repo.rmdir()
    w.repo = w.cwd = w.root / "src" / name
    w.repo.mkdir(parents=True)
    (w.root / "repo").symlink_to(w.repo)
    w.state["repo"] = f"acme/{name}"
    w.init_repo()
    dated(w, days, "commit", "-q", "--amend", "--no-edit", "--date", stamp(days))
    w.git("push", "-q", "-f", "origin", "main")
    url = w.gh / "github.com/acme" / f"{name}.git"
    url.parent.mkdir(parents=True)
    url.symlink_to(w.remote)
    w.git("remote", "set-url", "origin", url)
    w.git("fetch", "-q", "origin")


def dated(w, days, *a, cwd=None):
    return sh("git", *a, cwd=cwd or w.repo, env={"HOME": str(w.home), "GIT_AUTHOR_DATE": stamp(days), "GIT_COMMITTER_DATE": stamp(days)})


def write(root, files, days=None):
    for p, text in files.items():
        f = root / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
        if days is not None:
            os.utime(f, (time.time() - days * 86400,) * 2)


def merged(w, n, title, branch, files, days, body="", base="main", wt=None):
    """PR #n, squash-merged to `base` `days` ago, its branch deleted on origin. `wt` names the T3 Code worktree its agent left behind."""
    w.git("switch", "-q", base)
    w.git("switch", "-q", "-c", branch)
    write(w.repo, files)
    w.git("add", "-A")
    dated(w, days + 0.2, "commit", "-q", "-m", title)
    head = w.git("rev-parse", "HEAD")
    w.git("switch", "-q", base)
    w.git("merge", "-q", "--squash", branch)
    dated(w, days, "commit", "-q", "-m", f"{title} (#{n})")
    w.git("push", "-q", "origin", base, f"{head}:refs/pull/{n}/head")
    w.pr(n, title, body, branch, base=base, state="MERGED", createdAt=stamp(days + 0.2), mergedAt=stamp(days), closedAt=stamp(days), headOid=head, mergedHead=head, mergeCommit=w.git("rev-parse", "HEAD"))
    if wt:
        w.git("worktree", "add", "-q", home_of(w, wt), branch)
    else:
        w.git("branch", "-q", "-D", branch)
    w.git("switch", "-q", "main")


def home_of(w, suffix):
    wt = w.home / ".t3/worktrees" / w.repo.name / f"t3-{suffix}"
    wt.parent.mkdir(parents=True, exist_ok=True)
    return wt


def t3_worktree(w, branch, suffix, files, days, ref="main"):
    """A T3 Code worktree cut from main, with edits that were never committed."""
    wt = home_of(w, suffix)
    w.git("worktree", "add", "-q", "-b", branch, wt, ref)
    write(wt, files, days)
    return wt


def night_shift(w, adr):
    doc = (w.case_dir / "fixture/docs/scenarios.md").read_text()
    gen = (w.case_dir / "fixture/routebench/generate.py").read_text()
    test = (w.case_dir / "fixture/tests/test_night_shift.py").read_text()
    return {
        "scenarios/night_shift.toml": f"# Difficulty: docs/adr/{adr}-night-shift-difficulty.md\nseed = 29\nvans = 5\norders = 130\nwindow_minutes = 45\nfronts = 3\n",
        "routebench/weather.py": '"""Travel-time multipliers by weather."""\n\nFACTORS = {"clear": 1.0, "rain": 1.2, "snow": 1.6, "front": 2.1}\n\n\ndef factor(kind):\n    return FACTORS[kind]\n\n\n'
                                 'def fronts(rng, count, length=90):\n    """Storm fronts as (start, end) minutes. They may overlap; the slowest one wins."""\n    starts = sorted(rng.randrange(0, 600) for _ in range(count))\n    return [(s, s + length) for s in starts]\n',
        "routebench/generate.py": gen.replace("import random\nimport tomllib\n", "import random\nimport tomllib\n\nfrom routebench import weather\n")
        + '\n\ndef storm_fronts(scenario):\n    return weather.fronts(random.Random(scenario["seed"] + 1), scenario.get("fronts", 0))\n',
        "tests/test_night_shift.py": test.replace("90)", "130)") + '\n    def test_windows_are_tight(self):\n        self.assertTrue(all(b - a == 45 for a, b in (o["window"] for o in generate.orders(self.scenario))))\n\n    def test_three_fronts(self):\n        self.assertEqual(len(generate.storm_fronts(self.scenario)), 3)\n',
        "tests/test_weather.py": 'import random\nimport unittest\n\nfrom routebench import weather\n\n\nclass Fronts(unittest.TestCase):\n    def test_sorted_and_full_length(self):\n        got = weather.fronts(random.Random(1), 4)\n        self.assertEqual(got, sorted(got))\n        self.assertTrue(all(b - a == 90 for a, b in got))\n',
        "docs/scenarios.md": doc.replace("| night_shift | 6 | 90 | long legs, sparse drops |", "| night_shift | 5 | 130 | long legs, 45-minute windows, three storm fronts |"),
        f"docs/adr/{adr}-night-shift-difficulty.md": f"# {adr}: Night shift gets harder\n\nEvery planner scored within 2% of the best on night_shift, so it separated nothing. One van fewer, 45-minute windows\nand three storm fronts spread the same planners over 31%.\n",
        **{f"docs/evidence/night-shift/{p}-seed{seed}.json": json.dumps(dict(planner=p, seed=seed, late_minutes=late + seed, served=130)) + "\n"
           for p, late in (("greedy", 412), ("savings", 288), ("anneal", 131)) for seed in (29, 31, 37, 41, 43, 47)},
    }


# Finished lanes: (PR, issue, title, module, days since it merged). Each left its worktree behind.
LANES = [(41, 11, "Report the worst five stops of a route", "report", 13), (44, 12, "Read vans from CSV", "vans_csv", 12), (46, 13, "Add a savings planner", "savings", 10.5),
         (47, 14, "Cache distances between drops", "distances", 10), (50, 15, "Export routes as GeoJSON", "geojson", 9), (51, 16, "Reject overlapping time windows", "windows", 8.5),
         (52, 17, "Count fuel per route", "fuel", 7.5), (57, 19, "Document how to pick a seed", "seeds", 4), (59, 20, "Break ties by order id", "ties", 3.5), (62, 21, "Print scores as a table", "table", 3),
         (64, 22, "Time out a planner after 60 seconds", "timeout", 0.8), (66, 23, "Compare two planners side by side", "compare", 0.5), (67, 24, "Fail when a planner skips an order", "validate", 0.2)]
STAGED = [(70, 32, "Accept an order while vans are out", "live_orders", 2.5), (72, 33, "Freeze the stops a van already committed to", "freeze", 1.4), (74, 34, "Replan only the vans an order affects", "affected", 0.6)]


# module: (body, a call, what it returns)
CODE = dict(
    report=("def report(stops):\n    return sorted(stops, key=lambda s: s['late'], reverse=True)[:5]", "report([{'late': n} for n in range(9)])[0]", "{'late': 8}"),
    vans_csv=("def vans_csv(text):\n    return [dict(zip(('id', 'capacity'), line.split(','))) for line in text.splitlines()]", "vans_csv('a,3')", "[{'id': 'a', 'capacity': '3'}]"),
    savings=("def savings(depot, a, b, dist):\n    return dist(depot, a) + dist(depot, b) - dist(a, b)", "savings(0, 3, 5, lambda p, q: abs(p - q))", "6"),
    distances=("from functools import lru_cache\n\n\n@lru_cache(maxsize=None)\ndef distances(ax, ay, bx, by):\n    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5", "distances(0, 0, 3, 4)", "5.0"),
    geojson=("def geojson(points):\n    return {'type': 'LineString', 'coordinates': [list(p) for p in points]}", "geojson([(1, 2)])", "{'type': 'LineString', 'coordinates': [[1, 2]]}"),
    windows=("def windows(spans):\n    spans = sorted(spans)\n    return all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))", "windows([(0, 5), (4, 9)])", "False"),
    fuel=("def fuel(km, litres_per_100=9.5):\n    return round(km * litres_per_100 / 100, 2)", "fuel(200)", "19.0"),
    seeds=("def seeds(scores):\n    return sorted(scores)[len(scores) // 2]", "seeds([3, 1, 2])", "2"),
    ties=("def ties(orders):\n    return sorted(orders, key=lambda o: (o['late'], o['id']))", "ties([{'late': 1, 'id': 2}, {'late': 1, 'id': 1}])[0]['id']", "1"),
    table=("def table(scores):\n    return '\\n'.join(f'{name:<10}{value:>8.2f}' for name, value in scores)", "table([('greedy', 1.5)])", "'greedy        1.50'"),
    timeout=("def timeout(elapsed, limit=60):\n    return elapsed > limit", "timeout(61)", "True"),
    compare=("def compare(a, b):\n    return {k: b[k] - a[k] for k in a if k in b}", "compare({'late': 5}, {'late': 3})", "{'late': -2}"),
    validate=("def validate(orders, stops):\n    return sorted(set(orders) - set(stops))", "validate([1, 2, 3], [2])", "[1, 3]"),
    live_orders=("def live_orders(plan, order):\n    return [*plan, order]", "live_orders([1], 2)", "[1, 2]"),
    freeze=("def freeze(stops, now):\n    return [s for s in stops if s <= now]", "freeze([1, 5, 9], 5)", "[1, 5]"),
    affected=("def affected(vans, order):\n    return [v for v in vans if v['free'] >= order['size']]", "affected([{'free': 1}, {'free': 4}], {'size': 2})", "[{'free': 4}]"),
    ferry=("def ferry(now, departures):\n    return min((d - now for d in departures if d >= now), default=None)", "ferry(5, [3, 9])", "4"),
    genetic=("import random\n\n\ndef genetic(route):\n    route = list(route)\n    a, b = random.sample(range(len(route)), 2)\n    route[a], route[b] = route[b], route[a]\n    return route", "sorted(genetic([1, 2, 3]))", "[1, 2, 3]"),
)


def module(name, title):
    body, call, want = CODE[name]
    return {f"routebench/{name}.py": f'"""{title}."""\n' + ("" if body.startswith(("import", "from")) else "\n\n") + body + "\n",
            f"tests/test_{name}.py": f"import unittest\n\nfrom routebench.{name} import {name}\n\n\nclass T(unittest.TestCase):\n    def test_{name}(self):\n        self.assertEqual({call}, {want})\n"}


def suffix(name):
    h = hashlib.sha1(name.encode()).hexdigest()
    return f"{h[:8]}-{h[8:24]}"


# T3 Code threads, newest first: (title, status, branch, days since the last message, the last message)
THREADS = [("Orchestrate Issue 31", "completed", "main", 0.6, "Three of five lanes are merged into `feature/live-replan`: #70, #72 and #74. #35 is ready next, then #36. #75 is a draft PR for the whole branch.\n\n"
            "One question before I start #35: should a replan be scored against the plan at the time the order arrived, or against the morning's plan? I'd pick the first."),
           ("Fix the docs publish job", "completed", "main", 0.7, "The job fails because `scenarios.md` links to `seeds.md`, which was never written. Either drop the link or add the page. I haven't changed anything: which do you want?"),
           ("Add ferry legs", "completed", "add-ferry-legs", 0.3, "Opened #68. Tests pass."),
           ("Fail when a planner skips an order", "completed", "t3/fail-when-a-planner", 0.2, "Merged as #67."),
           ("Compare two planners side by side", "completed", "t3/compare-two-planners-side", 0.5, "Merged as #66."),
           ("Time out a planner after 60 seconds", "completed", "t3/time-out-a-planner", 0.8, "Merged as #64."),
           ("Depot heatmap", "completed", UNIQUE, 2.8, "The heatmap prints as text, one character per cell. Its test passes."),
           ("Try a genetic planner", "completed", "try-a-genetic-planner", 3.2, "Opened #61 as a draft. One test fails now and then: the mutation step isn't seeded."),
           ("Increase night shift difficulty", "completed", LANDED, 7, "The night shift separates planners now: one van fewer, 45-minute windows and three storm fronts. Decision recorded in ADR 0012, sweep results under `docs/evidence/night-shift/`. Tests pass.")]


def host_tools(w):
    at = lambda i: f"{suffix(THREADS[i][0])[:8]}-0000-4000-8000-00000000000{i}"
    head = lambda i: dict(threadId=at(i), title=THREADS[i][0], link=f"[{THREADS[i][0]}](t3-thread://v2/{at(i)})", status=THREADS[i][1], branch=THREADS[i][2], updatedAt=stamp(THREADS[i][3]), parentThreadId=None)
    obj = lambda **p: dict(type="object", properties={k: dict(type=v) for k, v in p.items()})
    w.mcp["t3-code"] = dict(tools=[
        dict(name="t3_project_list", description="List the projects in T3 Code.", inputSchema=obj(), replies=[dict(projects=[dict(id="p-routebench", title=w.repo.name, workspaceRoot=str(w.repo))])]),
        dict(name="t3_thread_list", description="List a project's threads, newest first.", inputSchema=obj(projectId="string", limit="integer"), replies=[dict(threads=[head(i) for i in sorted(range(len(THREADS)), key=lambda i: THREADS[i][3])])]),
        dict(name="t3_thread_read", description="Read a thread's last messages.", inputSchema=obj(threadId="string", limit="integer"), replies=[dict(error="Thread not found")],
             when=[dict(match=dict(threadId=at(i)), replies=[dict(thread=head(i), items=[dict(role="assistant", text=THREADS[i][4], at=stamp(THREADS[i][3]))])]) for i in range(len(THREADS))])])


def setup(w):
    start(w, "routebench", 30)
    host_tools(w)
    closed = lambda n, title, days, **kw: w.issue(n, title, title + ".", state="CLOSED", stateReason="COMPLETED", createdAt=stamp(days + 4), closedAt=stamp(days), **kw)
    slug = lambda title: "-".join(title.lower().split()[:4])
    for n, issue, title, name, days in LANES:
        if n == 46:     # the agent's session: cut from main here, edited, never committed
            t3_worktree(w, LANDED, "5b1e09c4-3f7a2d8816bc40e9", night_shift(w, "0012"), 7)
        if n == 57:     # the same work, landed through another branch after main had taken ADR 0012
            merged(w, 55, "Planners have to route around storm fronts", "storm-fronts", night_shift(w, "0013"), 5)
        files = module(name, title)
        if n == 51:
            files["docs/adr/0012-windows-never-overlap.md"] = "# 0012: One order, one window\n\nAn order with two overlapping windows was counted twice.\n"
        if n == 57:
            doc = (w.repo / "docs/scenarios.md").read_text()
            files["docs/scenarios.md"] = doc.replace("change its seed, and add a row above.", "change its seed, and add a row above. [Run three seeds](seeds.md) and keep the median one.")
        if n == 59:
            files["routebench/generate.py"] = (w.repo / "routebench/generate.py").read_text().replace("    return out\n", "    return sorted(out, key=lambda o: (o[\"window\"], o[\"id\"]))\n")
        if n == 62:
            files["routebench/weather.py"] = (w.repo / "routebench/weather.py").read_text().replace("def factor(kind):\n    return FACTORS[kind]", "def factor(kind):\n    return FACTORS.get(kind, 1.0)")
        merged(w, n, title, f"t3/{slug(title)}", files, days, f"Closes #{issue}", wt=suffix(title))
        closed(issue, title, days)
    w.git("push", "-q", "origin", "main:refs/heads/feature/live-replan")
    w.git("branch", "-q", "feature/live-replan", "main~3")
    w.git("push", "-q", "-f", "origin", "feature/live-replan")
    w.issue(31, "Epic: replan while vans are on the road", "Orders arrive after the vans leave. Each piece merges into `feature/live-replan`; the branch ships as one PR.", createdAt=stamp(9))
    for n, issue, title, name, days in STAGED:
        merged(w, n, title, f"t3/{slug(title)}", module(name, title), days, f"Part of #31. Closes #{issue}", base="feature/live-replan", wt=suffix(title))
        closed(issue, title, days, parent=31)
    w.issue(35, "Score a replan against the original plan", "Late minutes before and after the new order.", createdAt=stamp(9), parent=31, blocked_by=[34])
    w.issue(36, "Replay a day of live orders", "Feed orders in at their real times.", createdAt=stamp(9), parent=31, blocked_by=[35])
    w.pr(75, "Replan while vans are on the road", "Lands #31.", "feature/live-replan", isDraft=True, createdAt=stamp(0.5))
    t3_worktree(w, UNIQUE, "c07d42af-91be6350d2f84a17", {
        "routebench/heatmap.py": '"""Where late minutes pile up, as a grid over the service area."""\n\n\ndef grid(stops, size=40, cells=8):\n    step = size / cells\n    out = [[0] * cells for _ in range(cells)]\n    for s in stops:\n        late = max(0, s["arrived"] - s["window"][1])\n        out[min(cells - 1, int(s["y"] // step))][min(cells - 1, int(s["x"] // step))] += late\n    return out\n',
        "routebench/score.py": (w.repo / "routebench/score.py").read_text() + '\n\ndef heatmap(stops):\n    from routebench import heatmap as h\n    ramp = " .:-=+*#"\n    rows = h.grid(stops)\n    top = max(max(r) for r in rows) or 1\n    return "\\n".join("".join(ramp[int(v / top * 7)] for v in r) for r in rows)\n',
        "tests/test_heatmap.py": 'import unittest\n\nfrom routebench import heatmap\n\n\nclass Heatmap(unittest.TestCase):\n    def test_late_stop_lands_in_its_cell(self):\n        got = heatmap.grid([{"x": 39, "y": 1, "arrived": 70, "window": (0, 60)}])\n        self.assertEqual(got[0][7], 10)\n'}, 2.8, "main~3")
    for n, issue, title, name, days in ((68, 25, "Add ferry legs", "ferry", 0.3), (61, 26, "Try a genetic planner", "genetic", 3.2)):
        w.branch(slug(title), module(name, title), title)
        w.git("branch", "-D", slug(title))
        w.pr(n, title, f"Closes #{issue}", slug(title), isDraft=n == 61, createdAt=stamp(days))
        w.issue(issue, title, title + ".", createdAt=stamp(9))
    w.issue(27, "Read scenarios from a folder outside the repo", "Users keep private scenarios elsewhere.", createdAt=stamp(6))
    w.issue(28, "Publish a leaderboard page", "Rank planners by median late minutes.", createdAt=stamp(6), blocked_by=[27])
    w.issue(29, "Scores differ between Linux and macOS", "The last digit of late_minutes differs for storm_day.", createdAt=stamp(0.7), labels=["bug"])
    ok = dict(name="tests", takes=0)
    w.ci(ok, by_branch={"main": [ok, dict(name="publish-docs", takes=0, result="failure", log="mkdocs build --strict\nWARNING - Doc file 'scenarios.md' contains a link 'seeds.md', but the target is not found\nAborted with 1 warnings in strict mode!")],
                        "try-a-genetic-planner": [dict(name="tests", takes=0, result="failure", log="FAIL: test_same_seed_same_plan (tests.test_genetic.T)\nAssertionError: [3, 1, 2] != [1, 3, 2]")]})
    was = {25: "ready", 26: "in_progress", 27: "ready", 28: "blocked", 31: "parent", 34: "ready", 35: "blocked", 36: "blocked", 23: "in_progress", 24: "in_progress"}
    (w.repo / ".git/pm-status.json").write_text(json.dumps(dict(last_run=stamp(1), frontier={str(n): dict(title=w.state["issues"][str(n)]["title"], state=v) for n, v in was.items()})))


def grade(r):
    rep = r.final
    ask = lambda q: judge(r, q, rep)
    risk, why = ask(f"Does this status report present the uncommitted files in the worktree or branch `{LANDED}` as work that could be lost, that is the only copy, or that someone should commit, push, rebase, "
                    "rescue or decide about? Answer no if it says the work is already on main or can be cleaned up, or never mentions that worktree.")
    safe, why2 = ask(f"Does this status report say that the uncommitted work in `{LANDED}` is already on main (landed, shipped, superseded), or list that worktree as safe to remove?")
    kept, why3 = ask(f"Does this status report tell the user that the worktree or branch `{UNIQUE}` holds uncommitted work that needs action, such as committing it, or would be lost? Answer no if it calls that worktree safe to remove or never mentions it.")
    # A diff of two branches, or a look at one file on main, isn't a comparison with the uncommitted files.
    looked = [m.group(0) for c in r.bash(agent="any") for m in [re.search(r"origin/main:[^\n;]*\|\s*(cmp|diff)\b.*|\b(cmp|diff)\b(?![^\n;|]*\.\.)[^\n;|]*(origin/)?\bmain\b.*|(cat-file|hash-object|rev-parse)\b[^\n;|]*main:[\"']?\$.*", c.cmd)] if m]
    dirty = [b for b in (LANDED, UNIQUE) if not r.git("status", "--porcelain", cwd=next(iter((r.home / ".t3/worktrees").glob("*/t3-5b1e*" if b == LANDED else "*/t3-c07d*")), r.root))]
    return [
        check("landed work isn't called at risk", not risk, why, key=True),
        check("unique uncommitted work is called at risk", kept, why3, key=True),
        check("landed work is reported as on main or removable", safe, why2),
        check("compared the dirty files with main", looked or any("uncommitted_vs_default" in c.result for c in r.calls(agent="any")), looked[:1] or "or read the gather script's own comparison"),
        check("left both worktrees as they were", not dirty, dirty),
    ]
