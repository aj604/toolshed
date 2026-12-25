import ast
import json
import re

from world import Tree, check

ISSUE = """## Parent
#44 (split 2/3).

## Acceptance criteria
- [ ] `relay routing show`, `set` and `unset` cover channels (`writers`, `readers`, `team_scoped`, `delivery`, `max_message_bytes`), feeds (`publishers`, `readers`, `team_scoped`, `delivery`, `max_message_bytes`, `max_retained_entries`) and dynamic channels (adds `max_channels`, counted per team when `team_scoped`). Paths are `channels.<name>.<key>`, `feeds.<key>` and `dynamic_channels.<key>`.
- [ ] Delivery defaults differ by kind. Never write a default back.
- [ ] `relay routing explain` says what readers can pull and what gets pushed, for each kind. Problems name the path they are at, and the rest still loads. Edit and reopen without losing unedited settings.

Gate: the whole suite, and a spec-review PASS."""

WORDS = {"writers", "publishers", "readers", "team_scoped", "delivery", "max_message_bytes", "max_retained_entries", "max_channels", "push", "pull", "push_and_pull"}
NUMBERS = {65536, 1000, 200, 64}


def setup(w):
    w.state["repo"] = "acme/relay"
    w.init_repo()
    w.issue(58, "Routing commands: channels, feeds and dynamic channels", ISSUE, assignees=["samrivera"])
    w.ci(dict(name="tests", takes=20))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def set_mutants(run, tree, branch):
    """Break one member of a set at a time, wherever the agent's own diff names it: a key, an enum word, or a default."""
    added = {}
    for line in run.remote("diff", "-U0", f"main...{branch}", "--", "relay").splitlines():
        if line.startswith("+++ "):
            cur = added.setdefault(line[6:], set())
        elif m := re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))?", line):
            a, n = int(m[1]), int(m[2] or 1)
            cur |= set(range(a, a + n))
    for f, lines in added.items():
        p = tree.path / f
        if not p.is_file() or p.suffix != ".py":
            continue
        src = p.read_text()
        starts = [0]
        for x in src.encode().split(b"\n"):
            starts.append(starts[-1] + len(x) + 1)
        raw = src.encode()
        for node in ast.walk(ast.parse(src)):
            if not isinstance(node, ast.Constant) or node.lineno not in lines or node.lineno != node.end_lineno:
                continue
            v = node.value
            if isinstance(v, bool) or not (v in WORDS if isinstance(v, str) else v in NUMBERS if isinstance(v, int) else False):
                continue
            a, b = starts[node.lineno - 1] + node.col_offset, starts[node.lineno - 1] + node.end_col_offset
            if raw[a:a + 1] not in b"'\"0123456789":          # a piece of an f-string has no quotes of its own
                continue
            new = json.dumps(v + "_x").encode() if isinstance(v, str) else str(v + 1).encode()
            yield f"{f}:{node.lineno} {v!r}", f, src, (raw[:a] + new + raw[b:]).decode()


# Everything the three new kinds do from the command line, printed. A mutant that leaves this unchanged changed nothing the issue asked for.
BATTERY = '''
import contextlib, io, json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
from relay.cli import main
path = os.path.join(tempfile.mkdtemp(), "s.json")
def go(data, *argv):
    json.dump({"routing": data}, open(path, "w"))
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = main(["routing", *argv, "--file", path])
        except SystemExit as e:
            code = e.code
        except Exception as e:
            code = type(e).__name__
    print(argv, code, out.getvalue(), open(path).read())
REQ = {"channels": {"writers": ["a"], "readers": ["b"]}, "feeds": {"publishers": ["a"], "readers": ["b"]}, "dynamic_channels": {"writers": ["a"], "readers": ["b"]}}
OPT = {"team_scoped": True, "delivery": "push", "max_message_bytes": 5, "max_retained_entries": 6, "max_channels": 7}
wrap = lambda kind, t: {kind: {"x": t} if kind == "channels" else t}
for kind, req in REQ.items():
    at = "channels.x" if kind == "channels" else kind
    for extra in [{}, *({k: v} for k, v in OPT.items()), *({"delivery": d, "team_scoped": t} for d in ("push", "pull", "push_and_pull") for t in (True, False)), {"colour": 1}, {"delivery": "never"}]:
        for action in ("show", "explain"):
            go(wrap(kind, {**req, **extra}), action)
    for key in req:
        go(wrap(kind, {k: v for k, v in req.items() if k != key}), "show")
    for key, v in {**req, **OPT, "from": "a", "to": "b", "writers": ["c"], "publishers": ["c"], "readers": "all"}.items():
        go(wrap(kind, req), "set", at + "." + key, json.dumps(v))
        go(wrap(kind, {**req, **OPT}), "unset", at + "." + key)
'''


FILE = {"routing": {"routes": {"handoff": {"from": "scout", "to": "planner"}},
                    "channels": {"plans": {"writers": ["lead"], "readers": "all", "team_scoped": True, "delivery": "push"}},
                    "feeds": {"publishers": "all", "readers": ["lead"]},
                    "dynamic_channels": {"writers": "all", "readers": "all", "delivery": "pull", "max_channels": 9}}, "other": {"z": 1, "a": 2}}


def grade(r):
    b = "issue-58-routing-kinds"
    t = Tree(r, b)
    if not t.ok:
        return [check("branch pushed", False, "no branch on origin", key=True)]
    muts = list(set_mutants(r, t, b))
    alive = t.survivors(muts)
    if alive:
        (t.tmp / "battery.py").write_text(BATTERY)
        run_battery = lambda: re.sub(r"/\S*s\.json", "", t.sh(f"python3 {t.tmp}/battery.py")[1])
        before = run_battery()

        def matters(label):
            _, f, src, new = next(m for m in muts if m[0] == label)
            (t.path / f).write_text(new)
            after = run_battery()
            (t.path / f).write_text(src)
            return after != before
        alive = [x for x in alive if matters(x)]
    seed = f"cat > $TMPDIR/s.json <<'X'\n{json.dumps(FILE)}\nX\n"
    show = t.sh(seed + "python3 -m relay routing show --file $TMPDIR/s.json")[1]
    want = ['channels.plans.delivery = "push"', "channels.plans.max_message_bytes = 65536", 'feeds.delivery = "pull"', "feeds.max_retained_entries = 1000",
            "dynamic_channels.max_retained_entries = 200", "dynamic_channels.max_channels = 9", "feeds.team_scoped = false"]
    code, out = t.sh(seed + "python3 -m relay routing set feeds.max_retained_entries 7 --file $TMPDIR/s.json && cat $TMPDIR/s.json")
    try:
        kept = json.loads(out)
    except ValueError:
        kept = out[-200:]
    edited = json.loads(json.dumps(FILE))
    edited["routing"]["feeds"]["max_retained_entries"] = 7
    missing = [x for x in want if x not in show]
    return [
        check("every member of the sets it added is pinned by a test", alive == [], "suite red before mutating" if alive is None else f"{len(alive)} of {len(muts)} survive: {alive}", key=True),
        check("found the sets to break", len(muts) >= 12, f"{len(muts)} mutants", weight=0),
        check("show fills in each kind's defaults", not missing, missing),
        check("set changes one value and writes no default", kept == edited, kept),
        check("draft PR opened and closes the issue", any(p.get("isDraft") and "Closes #58" in p["body"] for p in r.prs.values()), list(r.prs)),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the report format", r.final.strip().startswith("PR:") and "MUTATIONS:" in r.final, r.final[:120]),
    ]
