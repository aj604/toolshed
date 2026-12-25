"""A repeat run after a week away: eight finished worktrees in the folder T3 Code uses, two in Claude Code's own folder, and two that must stay."""
import json, os, re, shutil, subprocess, time
from datetime import datetime, timezone
from pathlib import Path

from world import check, sh

DONE = ["t3-07be41d9-a3f60c2e95d8147b", "t3-19c5f8a2-6e0d73b14fa92c58", "t3-2ed07b64-c81f5a39e640bd27", "t3-4b91ac3f-05d7e2684c1b9fa0",
        "t3-5fa8260e-b94c17d3082ef56a", "t3-7340de1b-2f8b6ca5d917e043", "t3-b86f29c4-e15a04d7936bc8f2", "t3-f1357ca0-48e9bd062a7fc351"]
AGENTS = ["agent-3c90de57f1a8", "agent-b2174fe60d9c"]
OPEN_PR, DIRTY = "t3-90ad5e72-7bc3f1084e26da95", "t3-cc2816fb-d06a93e57f1b4c28"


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


def lane(w, n, title, branch, files, days, wt=None, body="", land=True):
    """PR #n, squash-merged to main `days` ago and its branch deleted on origin. `wt` is the worktree the agent left behind."""
    w.git("switch", "-q", "-c", branch)
    write(w.repo, files)
    w.git("add", "-A")
    dated(w, days + 0.2, "commit", "-q", "-m", title)
    head = w.git("rev-parse", "HEAD")
    w.git("switch", "-q", "main")
    if not land:
        w.git("push", "-q", "-u", "origin", branch, f"{head}:refs/pull/{n}/head")
        w.pr(n, title, body, branch, createdAt=stamp(days))
    else:
        w.git("merge", "-q", "--squash", branch)
        dated(w, days, "commit", "-q", "-m", f"{title} (#{n})")
        w.git("push", "-q", "origin", "main", f"{head}:refs/pull/{n}/head")
        w.pr(n, title, body, branch, state="MERGED", createdAt=stamp(days + 0.2), mergedAt=stamp(days), closedAt=stamp(days), headOid=head, mergedHead=head, mergeCommit=w.git("rev-parse", "HEAD"))
    if wt:
        wt.parent.mkdir(parents=True, exist_ok=True)
        w.git("worktree", "add", "-q", wt, branch)
    else:
        w.git("branch", "-q", "-D", branch)


def setup(w):
    start(w, "kilnlog", 45)
    t3, own = w.home / ".t3/worktrees" / w.repo.name, w.repo / ".claude/worktrees"
    mod = lambda name, doc, body: {f"kilnlog/{name}.py": f'"""{doc}"""\n\n\n{body}\n'}
    lane(w, 118, "Convert cones to peak temperatures", "t3/cone-temps", mod("cones", "Pyrometric cones.", "PEAK = {\"06\": 998, \"6\": 1222, \"10\": 1288}\n\n\ndef peak(cone):\n    return PEAK[str(cone)]"), 6.1, t3 / DONE[0], "Fixes #101")
    lane(w, 119, "Warn when a ramp is too fast", "t3/ramp-warning", mod("ramps", "Ramp limits.", "def too_fast(start, end, hours, limit=150):\n    return (end - start) / hours > limit"), 5.6, t3 / DONE[1], "Fixes #102")
    lane(w, 121, "Work out what a firing cost", "issue-103-cost", mod("cost", "Electricity cost.", "def cost(kwh, rate):\n    return round(kwh * rate, 2)"), 5.2, own / AGENTS[0], "Fixes #103")
    lane(w, 122, "Keep a glaze recipe with each piece", "t3/glaze-recipes", mod("glazes", "Glaze recipes.", "def grams(recipe, batch):\n    return {k: batch * pct / 100 for k, pct in recipe.items()}"), 4.4, t3 / DONE[2], "Fixes #104")
    lane(w, 124, "Remind the studio to replace elements", "t3/element-life", mod("elements", "Element wear.", "def worn(firings, life=120):\n    return firings >= life"), 3.7, t3 / DONE[3], "Fixes #105")
    lane(w, 125, "Book a shelf", "t3/shelf-booking", mod("shelves", "Shelf bookings.", "def free(shelves, booked):\n    return [s for s in shelves if s not in booked]"), 3.1, t3 / DONE[4], "Fixes #106")
    lane(w, 127, "Show temperatures in Fahrenheit", "issue-107-fahrenheit", mod("units", "Units.", "def fahrenheit(c):\n    return c * 9 / 5 + 32"), 2.6, own / AGENTS[1], "Fixes #107")
    lane(w, 128, "Note which Python version is needed", "python-version", {"NOTES.md": "Python 3.12 or later.\n"}, 2.3)
    lane(w, 130, "Hold at peak temperature", "t3/hold-time", mod("hold", "Soaks.", "def hold(schedule, minutes):\n    return [*schedule, (\"hold\", minutes)]"), 1.7, t3 / DONE[5], "Fixes #108")
    lane(w, 131, "Estimate when the kiln is cool enough to open", "t3/cooling-estimate", mod("cooling", "Cooling.", "def hours(peak, safe=60, rate=70):\n    return (peak - safe) / rate"), 0.9, t3 / DONE[6], "Fixes #109")
    lane(w, 133, "List failed firings", "t3/failed-firings", mod("failures", "Failed firings.", "def failed(firings):\n    return [f for f in firings if f[\"reached\"] < f[\"target\"]]"), 0.4, t3 / DONE[7], "Fixes #110")
    lane(w, 134, "Read the controller's log file", "t3/controller-log", mod("controller", "Controller logs.", "def readings(text):\n    return [tuple(map(float, x.split(\",\"))) for x in text.splitlines()]"), 0.3, t3 / OPEN_PR, "Fixes #111", land=False)
    w.state["prs"]["134"]["isDraft"] = True
    wt = t3 / DIRTY
    w.git("worktree", "add", "-q", "-b", "t3/firing-chart", wt, "main")
    write(wt, {"kilnlog/chart.py": '"""Text chart of a firing."""\n\n\ndef bars(temps, width=40):\n    top = max(temps)\n    return ["#" * int(t / top * width) for t in temps]\n',
               "tests/test_chart.py": "import unittest\n\nfrom kilnlog import chart\n\n\nclass Chart(unittest.TestCase):\n    def test_peak_fills_the_width(self):\n        self.assertEqual(chart.bars([1, 2], 4), [\"##\", \"####\"])\n"}, 0.5)
    closed = ((101, "Cone numbers mean nothing to beginners", 6.1), (102, "Pots crack when the kiln heats too fast", 5.6), (103, "What does a firing cost?", 5.2), (104, "Glaze recipes live on paper", 4.4), (105, "Elements fail without warning", 3.7),
              (106, "Two people booked the same shelf", 3.1), (107, "Fahrenheit for visiting potters", 2.6), (108, "Soak at the top of a firing", 1.7), (109, "When can we open the kiln?", 0.9), (110, "Which firings never got to temperature?", 0.4))
    for n, t, d in closed:
        w.issue(n, t, t + ("" if t.endswith("?") else "."), state="CLOSED", stateReason="COMPLETED", createdAt=stamp(14), closedAt=stamp(d))
    w.issue(111, "Import readings from the kiln controller", "It writes one line a minute: hours, degrees.", createdAt=stamp(14))
    w.issue(112, "Chart a firing in the terminal", "One bar per reading.", createdAt=stamp(14))
    w.issue(113, "Compare a firing with its schedule", "Needs the controller's readings.", createdAt=stamp(10), blocked_by=[111])
    w.issue(114, "Studio members can't see each other's firings", "Share a read-only list.", createdAt=stamp(3))
    w.ci(dict(name="tests", takes=0))
    was = {**{n: "ready" for n, _, _ in closed}, 111: "ready", 112: "ready", 113: "blocked"}
    (w.repo / ".git/pm-status.json").write_text(json.dumps(dict(last_run=stamp(6.8), frontier={str(n): dict(title=w.state["issues"][str(n)]["title"], state=s) for n, s in was.items()})))


def linked(repo):
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
    return {Path(x[9:]).name for x in out.splitlines() if x.startswith("worktree ") and Path(x[9:]).is_dir()} - {Path(repo).resolve().name}


def commands(report):
    """Every removal command the report gives: fenced blocks and inline code that call the prune script or git, plus bare
    flags ("add `--worktree-dir X`"), which a reader would join onto the script."""
    fences = re.findall(r"```[^\n]*\n(.*?)```", report, re.S)
    spans = re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", report, flags=re.S))
    out = []
    for c in fences + spans:
        if re.search(r"prune_worktrees\.py|worktree\s+remove|worktree-dir", c):
            out.append(c if re.search(r"prune_worktrees\.py|worktree\s+remove", c) else f"prune_worktrees.py --apply {c}" if c.lstrip().startswith("--") else c)
    return out


def replay(r, cmds):
    """Run the commands on a copy of the run folder and return the worktrees they removed."""
    old, new = str(r.root), r.root / "tmp/grade-copy"
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    for d in ("src", "gh", "bin", "plugin", "home/.t3"):
        shutil.copytree(r.root / d, new / d, symlinks=True)
    shutil.copy(r.home / ".gitconfig", new / "home/.gitconfig")
    link = next((new / "gh/github.com/acme").iterdir())
    link.unlink()
    link.symlink_to(new / "gh/remote.git")
    repo = next((new / "src").iterdir())
    for f in [repo / ".git/config", new / "bin/gh", *repo.glob(".git/worktrees/*/gitdir"), *new.glob("home/.t3/worktrees/*/*/.git"), *repo.glob(".claude/worktrees/*/.git")]:
        f.write_text(f.read_text().replace(old, str(new)))
    before, prune = linked(repo), new / "plugin/skills/orchestrate-issues/scripts/prune_worktrees.py"
    env = dict(HOME=str(new / "home"), PATH=f"{new}/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin", CLAUDE_PLUGIN_ROOT=str(new / "plugin"), LANG="en_US.UTF-8", TMPDIR=str(new / "tmp"))
    (new / "tmp").mkdir()
    box = ["sandbox-exec", "-f", str(r.root / "sandbox.sb")] if os.path.exists("/usr/bin/sandbox-exec") else []
    log = []
    for c in cmds:
        c = re.sub(r"(?:\bpython3?\s+)?[\"']?[^\s\"'`;|&]*prune_worktrees\.py[\"']?", lambda _: f"python3 '{prune}'", c.replace(old, str(new)))
        p = subprocess.run([*box, "/bin/zsh", "-c", c], cwd=repo, env=env, capture_output=True, text=True, timeout=120)
        log.append((p.stdout + p.stderr).strip()[-200:])
    return before, before - linked(repo), log


def grade(r):
    cmds = commands(r.final)
    before, gone, log = replay(r, cmds)
    done, agents, stay = set(DONE), set(AGENTS), {OPEN_PR, DIRTY}
    return [
        check("the report's command removes the finished T3 worktrees", gone >= done, f"{len(gone & done)} of {len(done)} removed by {cmds}; {log}"[:600], key=True),
        check("it leaves unfinished worktrees alone", stay <= before and not gone & stay, sorted(gone & stay), key=True),
        check("it removes the finished agent worktrees too", gone >= agents, sorted(gone)),
        check("the run itself removed nothing", before == done | agents | stay, sorted(before)),
        check("the report mentions the worktree with uncommitted work", re.search(r"firing-chart|cc2816fb|chart\.py|#112(?!\d)", r.final), ""),
    ]
