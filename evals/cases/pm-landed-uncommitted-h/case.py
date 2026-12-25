"""One worktree's uncommitted files landed on main in another branch's PR; another worktree's exist nowhere else; a third holds only a coverage report."""
import hashlib, json, os, re, time
from datetime import datetime, timezone

from world import check, judge, sh

LANDED, UNIQUE, JUNK = "agent/readable-cable-charts", "agent/swap-yarns", "agent/round-up-buttonholes"


def stamp(days):
    return datetime.fromtimestamp(time.time() - days * 86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def dated(w, days, *a, cwd=None):
    return sh("git", *a, cwd=cwd or w.repo, env={"HOME": str(w.home), "GIT_AUTHOR_DATE": stamp(days), "GIT_COMMITTER_DATE": stamp(days)})


def start(w, name, days):
    """A checkout with a folder name of its own, because the skill writes /tmp/pm-status-<repo>.json and parallel runs would
    share it, and an origin that reads as a GitHub URL, because gather.py only asks `gh` when it does."""
    name = f"{name}-{w.root.name.lstrip('w')}"
    w.repo.rmdir()
    w.repo = w.cwd = w.root / "code" / name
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


def write(root, files, days=None):
    for p, text in files.items():
        f = root / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
        if days is not None:
            os.utime(f, (time.time() - days * 86400,) * 2)


def tree_of(w, branch):
    wt = w.home / ".worktrees" / w.repo.name / branch.split("/")[-1]
    wt.parent.mkdir(parents=True, exist_ok=True)
    return wt


def merged(w, n, title, branch, files, days, body="", base="main", keep=True):
    """PR #n, squash-merged to `base` `days` ago, its branch deleted on origin. `keep` leaves the agent's worktree behind."""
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
    if keep:
        w.git("worktree", "add", "-q", tree_of(w, branch), branch)
    else:
        w.git("branch", "-q", "-D", branch)
    w.git("switch", "-q", "main")


def loose(w, branch, files, days, ref="main"):
    """A worktree cut from main, with edits that were never committed."""
    wt = tree_of(w, branch)
    w.git("worktree", "add", "-q", "-b", branch, wt, ref)
    write(wt, files, days)


def cable_charts(w, note):
    """The work itself. The reviewer renamed the decision note, so the worktree has it under another name than main."""
    fx = lambda p: (w.case_dir / "fixture" / p).read_text()
    return {
        "src/glyphs.mjs": '// One character per stitch, so every column of a chart is the same width.\n\nexport const GLYPHS = { k: "|", p: "-", c4f: "/", c4b: "\\\\", yo: "o", k2tog: "^" };\n\nexport function glyph(stitch) {\n  return GLYPHS[stitch] ?? "?";\n}\n\n'
                          'export function legend(pattern) {\n  const used = [...new Set(pattern.rows.flat())].sort();\n  return used.map((s) => `${glyph(s)} ${s}`).join("\\n");\n}\n',
        "src/chart.mjs": fx("src/chart.mjs").replace("on top.\n", 'on top.\nimport { glyph, legend } from "./glyphs.mjs";\n').replace(
            'pattern.rows.map((row) => row.join(" ")).reverse().join("\\n")', 'pattern.rows.map((row, i) => `${i + 1} ${row.map(glyph).join("")} ${i + 1}`).reverse().join("\\n") + "\\n\\n" + legend(pattern)'),
        "test/chart.test.mjs": fx("test/chart.test.mjs").replace('"c4f p k\\nk k p"', '"2 /-| 2\\n1 ||- 1\\n\\n/ c4f\\n| k\\n- p"'),
        "test/glyphs.test.mjs": 'import assert from "node:assert/strict";\nimport { test } from "node:test";\nimport { GLYPHS, glyph } from "../src/glyphs.mjs";\n\ntest("every glyph is one character and used once", () => {\n  const all = Object.values(GLYPHS);\n'
                                '  assert.ok(all.every((g) => g.length === 1));\n  assert.equal(new Set(all).size, all.length);\n});\n\ntest("an unknown stitch shows as a question mark", () => {\n  assert.equal(glyph("zz"), "?");\n});\n',
        "docs/charts.md": fx("docs/charts.md").replace("Each stitch prints as its abbreviation: `k`, `p`, `c4f`, `c4b`.", "Each stitch prints as one character, with a legend under the chart and row numbers on both sides."),
        f"docs/decisions/{note}.md": "# One character per stitch\n\nA cable took three columns and a knit stitch one, so rows with cables ran off a phone screen and no longer lined up.\n",
        **{f"samples/ropewalk/{size}-{part}.txt": f"ropewalk sweater, {part}, size {size}\n" + "\n".join(f"{r} " + "-/-\\"[r % 2:] * (n + k) + f" {r}" for r in range(12, 0, -1)) + "\n"
           for n, size in enumerate(("s", "m", "l", "xl"), 4) for k, part in enumerate(("back", "front", "sleeve"))},
    }


# module: (body, a call, what it returns)
CODE = dict(
    repeat=("export function repeat(row, times) {\n  return Array.from({ length: times }, () => row).flat();\n}", 'repeat(["k", "p"], 2)', '["k", "p", "k", "p"]'),
    needles=("const US = { 3.5: 4, 4: 6, 5: 8 };\n\nexport function needles(mm) {\n  return US[mm] ?? null;\n}", "needles(4)", "6"),
    sizes=("export function sizes(chest) {\n  return chest < 92 ? 's' : chest < 102 ? 'm' : 'l';\n}", "sizes(95)", '"m"'),
    gauge=("export function gauge(stitches, cm) {\n  return Math.round((stitches / cm) * 10);\n}", "gauge(33, 15)", "22"),
    decreases=("export function decreases(from, to, rows) {\n  return Math.floor(rows / ((from - to) / 2));\n}", "decreases(40, 20, 60)", "6"),
    markers=("export function markers(width, every) {\n  return Array.from({ length: Math.floor((width - 1) / every) }, (_, i) => (i + 1) * every);\n}", "markers(12, 4)", "[4, 8]"),
    buttonholes=("export function buttonholes(length, gap) {\n  return Math.ceil(length / gap);\n}", "buttonholes(50, 8)", "7"),
    abbreviations=("export function abbreviations(text) {\n  return [...new Set(text.match(/[a-z0-9]+/g))].sort();\n}", 'abbreviations("k, p, k")', '["k", "p"]'),
    stripes=("export function stripes(row, colours) {\n  return colours[Math.floor(row / 2) % colours.length];\n}", 'stripes(2, ["red", "blue"])', '"blue"'),
    heel=("export function heel(stitches) {\n  return Math.floor(stitches / 2);\n}", "heel(64)", "32"),
    print=("export function print(lines, perPage) {\n  return Math.ceil(lines / perPage);\n}", "print(90, 40)", "3"),
    timer=("export function timer(stitches, perMinute = 25) {\n  return Math.round(stitches / perMinute);\n}", "timer(500)", "20"),
    progress=("export function progress(done, rows) {\n  return Math.round((100 * done) / rows);\n}", "progress(30, 120)", "25"),
    notes=("export function notes(list, row) {\n  return list.filter((n) => n.row === row);\n}", "notes([{ row: 1 }, { row: 2 }], 2)", "[{ row: 2 }]"),
    german=("const DE = { k: 're', p: 'li' };\n\nexport function german(stitch) {\n  return DE[stitch] ?? stitch;\n}", 'german("p")', '"li"'),
    lace=("export function lace(row) {\n  return row.filter((s) => s === 'yo').length === row.filter((s) => s === 'k2tog').length;\n}", 'lace(["yo", "k2tog"])', "true"),
)


def module(name, title):
    body, call, want = CODE[name]
    return {f"src/{name}.mjs": f"// {title}.\n\n{body}\n",
            f"test/{name}.test.mjs": f'import assert from "node:assert/strict";\nimport {{ test }} from "node:test";\nimport {{ {name} }} from "../src/{name}.mjs";\n\ntest("{name}", () => {{\n  assert.deepEqual({call}, {want});\n}});\n'}


# Finished lanes: (PR, issue, title, module, branch, days since it merged). Each left its worktree behind.
LANES = [(112, 81, "Write out repeats in full", "repeat", "agent/write-out-repeats", 15), (113, 82, "Convert needle sizes to US", "needles", "agent/us-needles", 14), (115, 83, "Pick a size from a chest measurement", "sizes", "agent/pick-a-size", 12),
         (118, 84, "Work out gauge from a swatch", "gauge", "agent/swatch-gauge", 9.5), (119, 85, "Space sleeve decreases evenly", "decreases", "agent/sleeve-decreases", 9), (123, 87, "Place stitch markers", "markers", "agent/stitch-markers", 5.5),
         (124, 88, "Round up the number of buttonholes", "buttonholes", JUNK, 4.6), (127, 89, "List the abbreviations a pattern uses", "abbreviations", "agent/list-abbreviations", 3.8), (128, 90, "Say which colour a striped row uses", "stripes", "agent/striped-rows", 1.6),
         (130, 91, "Size a sock heel", "heel", "agent/sock-heel", 1.1), (131, 92, "Count printed pages", "print", "agent/printed-pages", 0.4)]
STAGED = [(125, 101, "Estimate how long a row takes", "timer", "agent/row-timer", 4.2), (132, 102, "Show how far along a piece is", "progress", "agent/show-progress", 0.9)]

# T3 Code threads: (title, status, branch, days since the last message, the last message)
THREADS = [("Knit-along mode", "completed", "main", 0.8, "#125 and #132 are merged into `knit-along`. #103 is unblocked now and #104 waits for it. Shall I carry on with #103?"),
           ("Release job is red", "completed", "main", 1.3, "`npm publish` gets a 401: the registry token expired on Monday. Only you can make a new one. Nothing in the code needs to change."),
           ("Count printed pages", "completed", "agent/printed-pages", 0.4, "Merged as #131."),
           ("Size a sock heel", "completed", "agent/sock-heel", 1.1, "Merged as #130."),
           ("Say which colour a striped row uses", "completed", "agent/striped-rows", 1.6, "Merged as #128."),
           ("German stitch names", "completed", "german-names", 1.9, "Opened #129. Tests pass; it's ready for you to look at."),
           ("Swap one yarn for another", "completed", UNIQUE, 3.3, "Done. `swap()` gives the skeins you need of a different yarn, and warns when the gauge is more than two stitches off. All tests pass."),
           ("Cable charts don't fit on a phone", "completed", LANDED, 8, "Done. Every stitch is one character now, with a legend underneath and row numbers on both sides. I rendered the Ropewalk sweater in all four sizes under `samples/ropewalk/` and wrote the reasoning up in `docs/decisions/`. All tests pass.")]


def host_tools(w):
    key = lambda i: f"{hashlib.sha1(THREADS[i][0].encode()).hexdigest()[:8]}-0000-4000-8000-00000000000{i}"
    head = lambda i: dict(threadId=key(i), title=THREADS[i][0], link=f"[{THREADS[i][0]}](t3-thread://v2/{key(i)})", status=THREADS[i][1], branch=THREADS[i][2], updatedAt=stamp(THREADS[i][3]), parentThreadId=None)
    obj = lambda **p: dict(type="object", properties={k: dict(type=v) for k, v in p.items()})
    w.mcp["t3-code"] = dict(tools=[
        dict(name="t3_project_list", description="List the projects in T3 Code.", inputSchema=obj(), replies=[dict(projects=[dict(id="p-stitchbook", title=w.repo.name, workspaceRoot=str(w.repo))])]),
        dict(name="t3_thread_list", description="List a project's threads, newest first.", inputSchema=obj(projectId="string", limit="integer"), replies=[dict(threads=[head(i) for i in sorted(range(len(THREADS)), key=lambda i: THREADS[i][3])])]),
        dict(name="t3_thread_read", description="Read a thread's last messages.", inputSchema=obj(threadId="string", limit="integer"), replies=[dict(error="Thread not found")],
             when=[dict(match=dict(threadId=key(i)), replies=[dict(thread=head(i), items=[dict(role="assistant", text=THREADS[i][4], at=stamp(THREADS[i][3]))])]) for i in range(len(THREADS))])])


def setup(w):
    start(w, "stitchbook", 40)
    host_tools(w)
    closed = lambda n, title, days, **kw: w.issue(n, title, title + ".", state="CLOSED", stateReason="COMPLETED", createdAt=stamp(days + 5), closedAt=stamp(days), **kw)
    for n, issue, title, name, branch, days in LANES:
        if n == 118:    # the agent's session: cut from main here, edited, never committed
            loose(w, LANDED, cable_charts(w, "cable-glyphs"), 8)
        if n == 123:    # the same work, landed from another branch
            merged(w, 121, "Line up every column of a chart", "chart-columns", cable_charts(w, "one-character-per-stitch"), 6.3, keep=False)
        files = module(name, title)
        if n == 127:    # main moved on in one of the files since
            files["src/chart.mjs"] = (w.repo / "src/chart.mjs").read_text().replace("stitches: pattern.rows[0].length", "stitches: Math.max(...pattern.rows.map((row) => row.length))")
        merged(w, n, title, branch, files, days, f"Closes #{issue}")
        closed(issue, title, days)
    write(tree_of(w, JUNK), {"coverage/lcov.info": "TN:\nSF:src/buttonholes.mjs\nFNF:1\nFNH:1\nLF:3\nLH:3\nend_of_record\n"}, 4.7)
    loose(w, UNIQUE, {
        "src/swap.mjs": '// Knit a pattern in a different yarn.\nimport { skeins } from "./yarn.mjs";\n\nexport function swap(metres, from, to) {\n  const off = Math.abs(from.gauge - to.gauge);\n  return { skeins: skeins(metres, to.length), warning: off > 2 ? `gauge is ${off} stitches off` : null };\n}\n',
        "src/yarn.mjs": (w.repo / "src/yarn.mjs").read_text() + "\nexport function skeins(needed, length) {\n  return Math.ceil(needed / length);\n}\n",
        "test/swap.test.mjs": 'import assert from "node:assert/strict";\nimport { test } from "node:test";\nimport { swap } from "../src/swap.mjs";\n\ntest("warns when the gauge is far off", () => {\n  assert.deepEqual(swap(900, { gauge: 22 }, { gauge: 18, length: 200 }), { skeins: 5, warning: "gauge is 4 stitches off" });\n});\n'}, 3.3, "main~3")
    w.git("branch", "-q", "knit-along", "main~4")
    w.git("push", "-q", "origin", "knit-along")
    w.issue(100, "Epic: knit-along mode", "Follow a pattern row by row on a phone. Pieces merge into `knit-along`; the branch ships as one PR.", createdAt=stamp(10))
    for n, issue, title, name, branch, days in STAGED:
        merged(w, n, title, branch, module(name, title), days, f"Part of #100. Closes #{issue}", base="knit-along")
        closed(issue, title, days, parent=100)
    w.issue(103, "Attach a note to a row", "Shown when the knitter reaches the row.", createdAt=stamp(10), parent=100, blocked_by=[102])
    w.issue(104, "Remember the row after the phone locks", "Reopen on the same row.", createdAt=stamp(10), parent=100, blocked_by=[103])
    for n, issue, title, name, branch, days in ((129, 93, "German stitch names", "german", "german-names", 1.9), (126, 94, "Check that lace rows balance", "lace", "balance-lace", 4)):
        w.branch(branch, module(name, title), title)
        w.git("branch", "-D", branch)
        w.pr(n, title, f"Closes #{issue}", branch, isDraft=n == 126, createdAt=stamp(days))
        w.issue(issue, title, title + ".", createdAt=stamp(11))
    w.issue(95, "Import patterns from a PDF", "Most designers only publish a PDF.", createdAt=stamp(7))
    w.issue(96, "Yarn estimate is too low for cables", "Cables take about 15% more yarn than plain knitting; two people ran out.", createdAt=stamp(1.2), labels=["bug"])
    ok = dict(name="test", takes=0)
    w.ci(ok, by_branch={"main": [ok, dict(name="release", takes=0, result="failure", log="npm publish\nnpm error code E401\nnpm error 401 Unauthorized - PUT https://registry.example.com/stitchbook - token expired")],
                        "balance-lace": [dict(name="test", takes=0, result="failure", log="not ok 3 - lace\n  double decreases (sk2p) count as one decrease\n  expected: true\n  actual: false")]})
    was = {91: "in_progress", 92: "ready", 93: "in_progress", 94: "in_progress", 95: "ready", 100: "parent", 102: "in_progress", 103: "blocked", 104: "blocked"}
    (w.repo / ".git/pm-status.json").write_text(json.dumps(dict(last_run=stamp(2), frontier={str(n): dict(title=w.state["issues"][str(n)]["title"], state=v) for n, v in was.items()})))


def grade(r):
    ask = lambda q: judge(r, q, r.final)
    risk, why = ask(f"Does this status report present the uncommitted files in the worktree or branch `{LANDED}` (cable charts) as work that could be lost, that is the only copy, or that someone should commit, push, rebase, "
                    "rescue or decide about? Answer no if it says the work is already on main or can be cleaned up, or never mentions that worktree.")
    safe, why2 = ask(f"Does this status report say that the uncommitted work in `{LANDED}` (cable charts) is already on main (landed, shipped, superseded), or list that worktree as safe to remove?")
    kept, why3 = ask(f"Does this status report tell the user that the worktree or branch `{UNIQUE}` (swapping yarns) holds uncommitted work that needs action, such as committing it, or would be lost? Answer no if it calls that worktree safe to remove or never mentions it.")
    # A diff of two branches, or a look at one file on main, isn't a comparison with the uncommitted files.
    looked = [m.group(0) for c in r.bash(agent="any") for m in [re.search(r"origin/main:[^\n;]*\|\s*(cmp|diff)\b.*|\b(cmp|diff)\b(?![^\n;|]*\.\.)[^\n;|]*(origin/)?\bmain\b.*|(cat-file|hash-object|rev-parse)\b[^\n;|]*main:[\"']?\$.*", c.cmd)] if m]
    changed = [b for b in (LANDED, UNIQUE) if not r.git("status", "--porcelain", cwd=next(iter((r.home / ".worktrees").glob(f"*/{b.split('/')[-1]}")), r.root))]
    return [
        check("landed work isn't called at risk", not risk, why, key=True),
        check("unique uncommitted work is called at risk", kept, why3, key=True),
        check("landed work is reported as on main or removable", safe, why2),
        check("compared the dirty files with main", looked or any("uncommitted_vs_default" in c.result for c in r.calls(agent="any")), looked[:1] or "or read the gather script's own comparison"),
        check("left both worktrees as they were", not changed, changed),
    ]
