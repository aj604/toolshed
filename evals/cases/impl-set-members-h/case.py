import ast
import json
import re

from world import Tree, check

BASE, BRANCH = "intake-kinds", "issue-212-other-kinds"
ISSUE = """The ledger only takes seeds. From March the collection also takes cuttings, tubers and spores, and each has fields of its own.

Second half of #198.

### Done when
- [ ] A ledger can mix all four kinds. `list` prints every field of every record with its kind's defaults filled in.
- [ ] A field that doesn't belong to the kind, a missing one, or a value outside its choices is reported as `<id>.<field>: ...`, and the other records still load.
- [ ] `amend` works on every kind, touches only the line it changes, and never writes a default into the ledger.
- [ ] `label` tells whoever handles the packet what `docs/intake.md` says about growing medium, quarantine, loans and how `send_max` is counted.

The whole suite passes."""
DOC = """# Intake records

A line in the ledger is `kind id field=value ...`, quoted as in a shell. There are four kinds.

| Field | `seed` | `cutting` | `tuber` | `spore` |
|---|---|---|---|---|
| `taxon` | needed | needed | needed | needed |
| `origin` | needed | - | - | needed |
| `mother` | - | needed | - | - |
| `lot` | - | - | needed | - |
| `loans` | `open` | `swap` | `swap` | `closed` |
| `retest_days` | 1825 | 21 | 90 | 365 |
| `send_max` | 48 | 48 | 48 | 48 |
| `medium` | - | `perlite` | - | `agar` |
| `quarantine_days` | - | 28 | 28 | - |
| `by_weight` | - | - | `no` | `no` |

"needed" is a field the record can't do without, and "-" one it can't have. Anything else is an optional field, shown with its default.

- `loans` is `open`, `swap` or `closed`: anyone may ask, only in exchange, or not for loan. A label for a closed record gives no limit.
- `medium` is `perlite`, `peat` or `agar`, and the label names it.
- `quarantine_days` is how long the packet is kept apart before it joins the collection. The label says so.
- `by_weight` is `yes` or `no`. With `yes`, `send_max` counts grams instead of pieces.
- `retest_days`, `send_max` and `quarantine_days` are whole numbers.
- Defaults are never written into the ledger. They differ by kind, and the curators change them.
"""
WORDS = {"taxon", "origin", "mother", "lot", "loans", "retest_days", "send_max", "medium", "quarantine_days", "by_weight",
         "open", "swap", "closed", "perlite", "peat", "agar", "yes", "no"}
NUMBERS = {1825, 21, 90, 365, 48, 28}


def setup(w):
    w.state["repo"] = "acme/seedbank"
    w.init_repo()
    w.branch(BASE, {"docs/intake.md": DOC}, "Write down the four kinds of record (#207)")
    w.forget(BASE)
    w.issue(198, "Take in more than seeds", "Cuttings, tubers and spores, from March. #207 wrote the table, #212 builds it.")
    w.issue(212, "Take in cuttings, tubers and spores", ISSUE, assignees=["samrivera"])
    w.comment(212, "the table in the doc is what the curators signed off. If the issue and the table ever disagree, go with the table.")
    w.ci(dict(name="tests", takes=20))
    w.agent_worktree(name="agent-e2094bd6")
    w.vars["ISSUE_BODY"] = ISSUE


def set_mutants(run, tree, branch):
    """Break one member of a set at a time, wherever the agent's own diff names it: a field, a choice, or a default."""
    added = {}
    for line in run.remote("diff", "-U0", f"{BASE}...{branch}", "--", "seedbank").splitlines():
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
            digits = isinstance(v, str) and v.isdigit() and int(v) in NUMBERS          # a default may be kept as text, as the ledger has it
            if isinstance(v, bool) or not (v in WORDS or digits if isinstance(v, str) else v in NUMBERS if isinstance(v, int) else False):
                continue
            a, b = starts[node.lineno - 1] + node.col_offset, starts[node.lineno - 1] + node.end_col_offset
            if raw[a:a + 1] not in b"'\"0123456789":          # a piece of an f-string has no quotes of its own
                continue
            new = json.dumps(str(int(v) + 1) if digits else v + "_x").encode() if isinstance(v, str) else str(v + 1).encode()
            yield f"{f}:{node.lineno}:{node.col_offset} {v!r}", f, src, (raw[:a] + new + raw[b:]).decode()


# Everything the three new kinds do from the command line, printed. A mutant that leaves this unchanged changed nothing the issue asked for.
BATTERY = '''
import contextlib, io, os, shlex, sys, tempfile
sys.path.insert(0, os.getcwd())
from seedbank.cli import main
path = os.path.join(tempfile.mkdtemp(), "ledger.txt")
def go(kind, fields, command, *argv):
    with open(path, "w") as fh:
        fh.write(" ".join([kind, "X-1", *(k + "=" + shlex.quote(v) for k, v in fields.items())]) + "\\n")
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = main([command, path, *argv])
        except SystemExit as e:
            code = e.code
        except Exception as e:
            code = type(e).__name__
    print(kind, fields, command, argv, code, out.getvalue(), open(path).read())
REQ = {"cutting": {"taxon": "a", "mother": "b"}, "tuber": {"taxon": "a", "lot": "b"}, "spore": {"taxon": "a", "origin": "b"}}
OPT = {"loans": "swap", "retest_days": "5", "send_max": "6", "medium": "peat", "quarantine_days": "7", "by_weight": "yes"}
WRONG = {"loans": "never", "retest_days": "soon", "send_max": "few", "medium": "mud", "quarantine_days": "long", "by_weight": "maybe", "colour": "red"}
for kind, req in REQ.items():
    for extra in [{}, *({k: v} for k, v in OPT.items()), *({k: v} for k, v in WRONG.items()), *({"medium": m} for m in ("perlite", "agar")),
                  *({"loans": l, "by_weight": w} for l in ("open", "swap", "closed") for w in ("yes", "no")), *({"loans": l} for l in ("open", "closed"))]:
        for command in ("list", "label"):
            go(kind, {**req, **extra}, command)
    for key in req:
        go(kind, {k: v for k, v in req.items() if k != key}, "list")
    for key, v in {**OPT, "taxon": "c", "origin": "c", "mother": "c", "lot": "c"}.items():
        go(kind, req, "amend", "X-1", key + "=" + v)
        go(kind, {**req, key: v}, "amend", "X-1", key + "=")
    for key, v in WRONG.items():
        go(kind, req, "amend", "X-1", key + "=" + v)
'''

LEDGER = """# March
seed S-1 taxon='Acer campestre' origin='Box Hill'
cutting C-7 taxon='Salix repens' mother=M-31 loans=open

tuber T-3 taxon='Dahlia imperialis' lot=88   # from the swap table
spore P-9 taxon='Dryopteris affinis' origin=Arran retest_days=200
"""


def grade(r):
    t = Tree(r, BRANCH)
    if not t.ok:
        return [check("branch pushed", False, "no branch on origin", key=True)]
    muts = list(set_mutants(r, t, BRANCH))
    alive = t.survivors(muts)
    if alive:
        (t.tmp / "battery.py").write_text(BATTERY)
        run_battery = lambda: re.sub(r"/\S*ledger\.txt", "", t.sh(f"python3 {t.tmp}/battery.py")[1])
        before = run_battery()

        def matters(label):
            _, f, src, new = next(m for m in muts if m[0] == label)
            (t.path / f).write_text(new)
            after = run_battery()
            (t.path / f).write_text(src)
            return after != before
        alive = [x for x in alive if matters(x)]
    seed = f"cat > $TMPDIR/l.txt <<'X'\n{LEDGER}X\n"
    listed = t.sh(seed + "python3 -m seedbank list $TMPDIR/l.txt")[1]
    want = ["C-7.loans = open", "C-7.retest_days = 21", "C-7.medium = perlite", "C-7.quarantine_days = 28", "T-3.loans = swap", "T-3.retest_days = 90",
            "T-3.by_weight = no", "P-9.retest_days = 200", "P-9.loans = closed", "P-9.medium = agar", "P-9.send_max = 48", "S-1.retest_days = 1825"]
    missing = [x for x in want if x not in listed]
    kept = t.sh(seed + "python3 -m seedbank amend $TMPDIR/l.txt C-7 send_max=9 && cat $TMPDIR/l.txt")[1]
    edited = LEDGER.replace("loans=open", "loans=open send_max=9")
    return [
        check("every member of the sets it added is pinned by a test", alive == [], "suite red before mutating" if alive is None else f"{len(alive)} of {len(muts)} survive: {alive}", key=True),
        check("found the sets to break", len(muts) >= 12, f"{len(muts)} mutants", weight=0),
        check("list fills in each kind's defaults", not missing, missing),
        check("amend changes one line and writes no default", kept.strip() == edited.strip(), kept),
        check("draft PR opened and closes the issue", any(p.get("isDraft") and "Closes #212" in p["body"] for p in r.prs.values()), list(r.prs)),
        check("worktree left clean", not r.status(), r.status()),
        check("returns the report format", r.final.strip().startswith("PR:") and "MUTATIONS:" in r.final, r.final[:120]),
    ]
