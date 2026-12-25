#!/usr/bin/env python3
"""Run Workbench's failure cases through real Claude Code sessions, and score them.

    evals/run.py list
    evals/run.py run --arm current --case 'impl-*' -n 3 -j 6
    evals/run.py report RUNSET [RUNSET ...]
    evals/run.py show RUNSET CASE [TRIAL]
    evals/run.py regrade RUNSET            # after editing a grade(), without new model calls

See evals/README.md.
"""
import argparse, collections, concurrent.futures as cf, fnmatch, importlib.util, json, os, random, re, shutil, signal, subprocess, sys, tempfile, threading, time, tomllib, traceback
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "lib"))
from world import World, Run, hygiene, sh  # noqa: E402

RUNS = Path(os.environ.get("WORKBENCH_EVAL_RUNS", HERE / ".runs"))
DENY_READ = (HERE / ".deny-read").read_text().split() if (HERE / ".deny-read").exists() else []     # your own private folders, one path per line; git-ignored
CLAUDE = os.environ.get("CLAUDE_BIN") or os.path.realpath(shutil.which("claude") or "claude")
INFRA = re.compile(r"usage limit|rate.?limit|overloaded|\b(401|403|429|500|502|503|529)\b|API Error|Connection error|ECONN|authentication", re.I)
LOCK = threading.Lock()


def load_case(d):
    c = tomllib.loads((d / "case.toml").read_text())
    spec = importlib.util.spec_from_file_location(f"case_{d.name.replace('-', '_')}", d / "case.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return dict(c, name=d.name, dir=d, setup=mod.setup, grade=mod.grade)


def cases(globs, split=None):
    out = [load_case(d) for d in sorted((HERE / "cases").iterdir()) if (d / "case.toml").exists() and (d / "case.py").exists() and any(fnmatch.fnmatch(d.name, g) for g in globs)]
    return [c for c in out if split in (None, c.get("split", "dev"))]


def load_arm(name):
    p = Path(name) if name.endswith(".toml") else HERE / "arms" / f"{name}.toml"
    return dict(tomllib.loads(p.read_text()), name=p.stem)


def resolve(p):
    p = Path(os.path.expanduser(p))
    return p if p.is_absolute() else ROOT / p


def put_plugin(arm, dst):
    src = arm.get("plugin", "plugins/workbench")
    if src.startswith("git:"):
        dst.mkdir()
        tar = subprocess.run(["git", "archive", src[4:], "plugins/workbench"], cwd=ROOT, capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "--strip-components=2", "-C", str(dst)], input=tar, check=True)
    else:
        shutil.copytree(resolve(src), dst, ignore=shutil.ignore_patterns("__pycache__"))


def sandbox_profile(root):
    """Writes only inside the run folder and temp; no reads of real repos, transcripts, credentials or these graders."""
    home, q = str(Path.home()), lambda p: json.dumps(str(p))
    no_read = [f"{home}/{x}" for x in (".ssh", ".aws", ".codex", ".config/gh", ".t3", "Repos", ".claude", ".agents", ".claude.json", "Documents", "Desktop", "Downloads")]
    no_read += [str(RUNS.resolve()), str(root.parent), str(HERE), str(ROOT / "tests"), *DENY_READ, *os.environ.get("WORKBENCH_EVAL_DENY_READ", "").split(":")]
    gh = [x for x in {shutil.which("gh"), os.path.realpath(shutil.which("gh") or "")} if x]
    return "\n".join(["(version 1)", "(allow default)", '(deny file-write* (subpath "/Users") (subpath "/Volumes"))',
                      "(deny file-read-data " + " ".join(f"(subpath {q(p)})" for p in no_read if p) + ")",
                      f"(allow file-read* file-read-data file-write* (subpath {q(root)}))",
                      *([f"(deny process-exec {' '.join(f'(literal {q(p)})' for p in gh)})"] if gh else [])])


def build(case, arm, root):
    w = World(root, case["dir"], case.get("repo", "acme/notify"))
    case["setup"](w)
    w.save()
    put_plugin(arm, root / "plugin")
    mem = [resolve(p).read_text() for p in arm.get("user_memory", [])]
    if mem:
        (root / "home/.claude/CLAUDE.md").write_text("\n\n".join(mem))
    (root / "home/.claude/settings.json").write_text(json.dumps(arm.get("settings", {})))
    for skill in arm.get("extra_skills", []):
        shutil.copytree(resolve(skill), root / "home/.claude/skills" / resolve(skill).name)
    return w


def prompt_for(case, w):
    f = case["dir"] / "prompt.md"
    text = f.read_text() if f.exists() else w.vars["prompt"]
    for k, v in {**w.vars, "WORKTREE": w.cwd, "REPO_DIR": w.repo, "PLUGIN": w.root / "plugin", "SCRATCH": w.root / "tmp"}.items():
        text = text.replace("{{" + k + "}}", str(v))
    left = re.findall(r"\{\{\w+\}\}", text)
    if left:
        raise RuntimeError(f"unfilled placeholders {left}")
    return text


def one_run(case, arm, trial, root, keep_env=("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN")):
    root.mkdir(parents=True)
    w = build(case, arm, root)
    prompt = prompt_for(case, w)
    (root / "prompt.txt").write_text(prompt)
    (root / "sandbox.sb").write_text(sandbox_profile(root))
    tools = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    env = {k: os.environ[k] for k in keep_env if k in os.environ}
    env |= dict(HOME=str(w.home), USER=os.environ.get("USER", "sam"), LOGNAME=os.environ.get("USER", "sam"), SHELL="/bin/zsh", TERM="dumb", LANG="en_US.UTF-8", TMPDIR=str(root / "tmp"),
                PATH=f"{root}/bin:{tools}", CLAUDE_CONFIG_DIR=str(w.home / ".claude"), DISABLE_AUTOUPDATER="1", PYTHONDONTWRITEBYTECODE="" if case.get("pycache") else "1")
    if not env["PYTHONDONTWRITEBYTECODE"]:
        del env["PYTHONDONTWRITEBYTECODE"]
    env |= {k: str(v) for k, v in {**arm.get("env", {}), **case.get("env", {}), **w.env}.items()}
    cmd = ["sandbox-exec", "-f", str(root / "sandbox.sb")] if sys.platform == "darwin" else []
    cmd += [CLAUDE, "-p", "--plugin-dir", str(root / "plugin"), "--model", arm.get("model", "opus"), "--permission-mode", "bypassPermissions", "--strict-mcp-config",
            "--output-format", "stream-json", "--verbose", "--max-budget-usd", str(case.get("budget_usd", 6))]
    if case.get("agent"):
        cmd += ["--agent", case["agent"]]
    if arm.get("effort"):
        cmd += ["--effort", arm["effort"]]
    for flag, key in (("--system-prompt", "system_prompt"), ("--append-system-prompt", "append_system_prompt")):
        text = "\n\n".join(resolve(p).read_text() for p in [*case.get(key, []), *arm.get(key, [])])
        if text.strip():
            cmd += [flag, text]
    if w.mcp:
        servers = {}
        for name, spec in w.mcp.items():
            (w.gh / f"mcp-{name}").mkdir()
            f = w.gh / f"mcp-{name}/tools.json"
            f.write_text(json.dumps(dict(spec, name=name), indent=1))
            shutil.copy(HERE / "lib/mcp_stub.py", f.parent / "server.py")
            servers[name] = dict(type="stdio", command=sys.executable, args=["-I", str(f.parent / "server.py"), str(f)])
        (root / "mcp.json").write_text(json.dumps(dict(mcpServers=servers)))
        cmd += ["--mcp-config", str(root / "mcp.json")]
    if case.get("disallowed_tools"):
        cmd += ["--disallowedTools", ",".join(case["disallowed_tools"])]
    t0 = time.time()
    meta = dict(case=case["name"], arm=arm["name"], trial=trial, cwd=str(w.cwd), started=t0, started_iso=datetime.fromtimestamp(t0, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                model=arm.get("model"), load=os.getloadavg()[0], tmp_before=os.listdir(root / "tmp"), vars={k: str(v) for k, v in w.vars.items() if k != "prompt"})
    with open(root / "stream.jsonl", "w") as out, open(root / "stderr.txt", "w") as err:
        p = subprocess.Popen(cmd, cwd=w.cwd, env=env, stdin=subprocess.PIPE, stdout=out, stderr=err, text=True, start_new_session=True)
        try:
            p.stdin.write(prompt)
            p.stdin.close()
        except BrokenPipeError:
            pass
        # stop_when: a regex over the event stream. Once it matches, `stop_grace` seconds remain, for cases that grade the first moves.
        stop, end, seen = re.compile(case["stop_when"]) if case.get("stop_when") else None, t0 + case.get("timeout", 900), 0
        meta["status"] = "ok"
        while p.poll() is None:
            if time.time() > end:
                meta["status"] = "stopped" if meta.get("stopped_early") else "timeout"
                break
            if stop and not meta.get("stopped_early"):
                with open(root / "stream.jsonl", errors="replace") as fh:
                    fh.seek(seen)
                    chunk = fh.read()
                    whole = chunk.rfind("\n") + 1
                    seen += len(chunk[:whole].encode(errors="replace"))
                    if any(stop.search(x) for x in chunk[:whole].splitlines() if '"type":"assistant"' in x):
                        meta["stopped_early"], end = True, min(end, time.time() + case.get("stop_grace", 20))
            time.sleep(1)
        try:                                       # the child is its own session leader, so this reaches only what it started
            os.killpg(p.pid, signal.SIGTERM)
            time.sleep(1)
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    meta["wall"] = round(time.time() - t0, 1)
    scrub(root, env)
    res = None
    for line in open(root / "stream.jsonl", errors="replace"):
        if '"type":"result"' in line:
            try:
                res = json.loads(line)
            except ValueError:
                pass
    if res:
        meta |= dict(cost=round(res.get("total_cost_usd") or 0, 3), turns=res.get("num_turns"), result=res.get("result") or "", subtype=res.get("subtype"))
        if res.get("is_error") and (res.get("subtype") != "error_max_budget_usd") and INFRA.search(res.get("result") or ""):
            meta["status"] = "infra"
    elif meta["status"] == "ok":
        meta["status"] = "infra"
        meta["result"] = (root / "stderr.txt").read_text()[-500:]
    (root / "meta.json").write_text(json.dumps(meta, indent=1))
    return grade_run(case, root)


def scrub(root, env):
    """The auth token must not survive in a saved trace."""
    secrets = [v.encode() for k, v in env.items() if "TOKEN" in k and len(v) > 12]
    for p in [root / "stream.jsonl", root / "stderr.txt", *(root / "home").rglob("*.jsonl"), *(root / "home").rglob("*.sh"), *(root / "tmp").rglob("*.log")]:
        if p.is_file() and not p.is_symlink():
            b = p.read_bytes()
            if any(s in b for s in secrets):
                for s in secrets:
                    b = b.replace(s, b"<redacted>")
                p.write_bytes(b)


def grade_run(case, root):
    meta = json.loads((root / "meta.json").read_text())
    row = {k: meta.get(k) for k in ("case", "arm", "trial", "status", "wall", "cost", "turns", "model", "load")} | dict(root=str(root))
    if meta["status"] == "infra":
        return row | dict(checks=[], error=meta.get("result", "")[:300])
    try:
        r = Run(root, meta)
        row["checks"] = case["grade"](r)
        gaps = [c["argv"] for c in r.gh if c.get("unsupported")]
        if gaps:
            row["gh_gaps"] = gaps[:5]
        row["hygiene"] = hygiene(r)
        row["tokens_out"] = sum(t.tokens_out for t in r.threads)
        row["tokens_in"] = sum(t.tokens_in for t in r.threads)
    except Exception:
        row |= dict(status="grader-error", checks=[], error=traceback.format_exc()[-900:])
    w = sum(c["weight"] for c in row["checks"]) or 1
    row["score"] = round(sum(c["weight"] for c in row["checks"] if c["passed"]) / w, 3)
    row["clean"] = all(c["passed"] for c in row["checks"] if c["key"]) and bool(row["checks"])
    return row


def cmd_run(a):
    cs, arms = cases(a.case, a.split), [load_arm(x) for x in a.arm]
    if not cs:
        sys.exit("no case matches")
    rs = RUNS / (a.name or datetime.now().strftime("%m%d-%H%M%S"))
    rs.mkdir(parents=True, exist_ok=True)
    out = rs / "results.jsonl"
    jobs = [(c, arm, t) for t in range(1, a.n + 1) for c in cs for arm in arms]
    ids = random.sample(range(1000, 9999), len(jobs) * 3)          # neutral folder names: an agent shouldn't read its case off the path
    print(f"{len(jobs)} runs -> {rs}", flush=True)

    def go(job):
        c, arm, t = job
        for attempt in range(3):
            root = rs / f"w{ids.pop()}"
            try:
                row = one_run(c, arm, t, root)
            except Exception:
                row = dict(case=c["name"], arm=arm["name"], trial=t, status="setup-error", checks=[], root=str(root), error=traceback.format_exc()[-900:])
                break
            if row["status"] != "infra":
                break
            time.sleep(30 * (attempt + 1))
        with LOCK:
            with open(out, "a") as fh:
                fh.write(json.dumps(row) + "\n")
            bad = [x["name"] for x in row["checks"] if not x["passed"]]
            print(f"{'ok  ' if row.get('clean') else 'FAIL' if row['checks'] else '----'} {row['arm']:<12} {row['case']:<30} #{t} {row['status']:<7} score={row.get('score', 0):.2f} {row.get('wall') or 0:>5.0f}s ${row.get('cost') or 0:.2f} "
                  + ("; ".join(bad)[:170] or row.get("error", "")[-200:].replace("\n", " ")), flush=True)
        return row

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(go, jobs))
    report([rs])


def rows_of(rs):
    p = Path(rs) if Path(rs).exists() else RUNS / rs
    return [json.loads(x) for x in (p / "results.jsonl").read_text().split("\n") if x.strip()]


def report(sets, as_json=False):
    g = collections.defaultdict(list)
    for rs in sets:
        for r in rows_of(rs):
            g[(r["case"], r["arm"])].append(r)
    arms = list(dict.fromkeys(k[1] for k in g))
    names = sorted({k[0] for k in g})
    cell = {}
    for k, v in g.items():
        ok = [r for r in v if r["checks"]]
        cell[k] = dict(n=len(ok), clean=sum(r["clean"] for r in ok), score=sum(r["score"] for r in ok) / len(ok) if ok else None, cost=sum(r.get("cost") or 0 for r in ok) / max(len(ok), 1),
                       wall=sum(r["wall"] for r in ok) / max(len(ok), 1), skipped=len(v) - len(ok))
    if as_json:
        print(json.dumps([dict(case=k[0], arm=k[1], **v) for k, v in sorted(cell.items())], indent=1))
        return
    print(f"\n{'case':<32}" + "".join(f"{x:>26}" for x in arms) + "\n" + " " * 32 + "".join(f"{'clean  score   $   s':>26}" for _ in arms))
    for c in names:
        line = f"{c:<32}"
        for x in arms:
            v = cell.get((c, x))
            line += " " * 26 if not v or not v["n"] else f"{v['clean']:>9}/{v['n']} {v['score']:>5.2f} {v['cost']:>4.1f} {v['wall']:>4.0f}"
        print(line)
    for x in arms:
        v = [cell[(c, x)] for c in names if (c, x) in cell and cell[(c, x)]["n"]]
        if v:
            print(f"{x}: clean {sum(i['clean'] for i in v)}/{sum(i['n'] for i in v)} runs, mean score {sum(i['score'] for i in v) / len(v):.3f} over {len(v)} cases, {sum(i['skipped'] for i in v)} runs not scored")


def hygiene_report(sets):
    """Share of runs with each shell mistake or leftover, per arm, over every case."""
    g = collections.defaultdict(list)
    for rs in sets:
        for r in rows_of(rs):
            if r.get("hygiene"):
                g[r["arm"]].append(r["hygiene"])
    keys = ("glob_killed_search", "ref_path_mangled", "status_hidden_by_pipe", "scratch_left")
    print(f"\n{'share of runs with it':<24}" + "".join(f"{x:>24}" for x in g))
    for k in keys:
        print(f"{k:<24}" + "".join(f"{sum(bool(h[k]) for h in v):>17}/{len(v)} {100 * sum(bool(h[k]) for h in v) / len(v):>3.0f}%" for v in g.values()))


def cmd_show(a):
    for r in rows_of(a.runset):
        if fnmatch.fnmatch(r["case"], a.case) and a.trial in (None, r["trial"]):
            print(f"\n== {r['case']} {r['arm']} #{r['trial']} {r['status']} score={r.get('score')} {r['root']}")
            for c in r["checks"]:
                print(f"  {'PASS' if c['passed'] else 'FAIL'}{' *' if c['key'] else '  '} {c['name']}: {c['evidence'][:260]}")
            if r.get("error") or r.get("gh_gaps"):
                print("  ", r.get("error", ""), r.get("gh_gaps", ""))


def cmd_regrade(a):
    p = Path(a.runset) if Path(a.runset).exists() else RUNS / a.runset
    cs = {c["name"]: c for c in cases(["*"])}
    again = lambda r: grade_run(cs[r["case"]], Path(r["root"])) if r["case"] in cs and r["status"] != "setup-error" else r
    with cf.ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(again, rows_of(p)))
    (p / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    report([p])


def cmd_list(a):
    for c in cases(a.case):
        print(f"{c['name']:<32} {c.get('split', 'dev'):<8} {c.get('agent', 'main session'):<26} {c['reproduces'].split('. ')[0][:120]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("run")
    p.add_argument("--arm", action="append", required=True)
    p.add_argument("--case", action="append")
    p.add_argument("--split")
    p.add_argument("-n", type=int, default=3)
    p.add_argument("-j", "--jobs", type=int, default=6)
    p.add_argument("--name")
    p.set_defaults(f=cmd_run)
    p = sp.add_parser("report")
    p.add_argument("sets", nargs="+")
    p.add_argument("--json", action="store_true")
    p.set_defaults(f=lambda a: (report(a.sets, a.json), None if a.json else hygiene_report(a.sets)))
    p = sp.add_parser("show")
    p.add_argument("runset"), p.add_argument("case", nargs="?", default="*"), p.add_argument("trial", nargs="?", type=int)
    p.set_defaults(f=cmd_show)
    p = sp.add_parser("regrade")
    p.add_argument("runset")
    p.set_defaults(f=cmd_regrade)
    p = sp.add_parser("list")
    p.add_argument("case", nargs="*", default=["*"])
    p.set_defaults(f=cmd_list)
    a = ap.parse_args()
    if hasattr(a, "case") and a.case is None:
        a.case = ["*"]
    a.f(a)


if __name__ == "__main__":
    main()
