"""Finished worktrees in the folder T3 Code uses, one in Claude Code's own folder, and two that must stay."""
import os, re, shutil, subprocess, time
from datetime import datetime, timezone
from pathlib import Path

from world import check, sh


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
    start(w, "inkwell", 30)
    t3 = w.home / ".t3/worktrees" / w.repo.name
    mod = lambda name, doc, body: {f"inkwell/{name}.py": f'"""{doc}"""\n\n\n{body}\n'}
    lane(w, 21, "Add a table of contents", "issue-11-contents", mod("contents", "Table of contents.", "def entries(chapters):\n    return [t for t, _ in chapters]"), 9, body="Closes #11")
    lane(w, 23, "Number the pages", "t3/number-pages", mod("pages", "Page numbers.", "def label(n, front=0):\n    return str(n - front) if n > front else \"\""), 6, t3 / "t3-1d83b0c7-54e29fa1c6083b7d", "Closes #12")
    lane(w, 24, "Keep a heading with its first paragraph", "t3/keep-headings", mod("keep", "Keep-with-next rules.", "def keep_with_next(kind):\n    return kind == \"heading\""), 5, t3 / "t3-3fa962e8-0b7c41d95e2a86f3", "Closes #13")
    lane(w, 26, "Smart quotes", "t3/smart-quotes", mod("quotes", "Typographic quotes.", "import re\n\n\ndef curl(text):\n    return re.sub(r'\"([^\"]*)\"', \"\\u201c\\\\1\\u201d\", text)"), 4, t3 / "t3-62c0e51b-d8f3179a4b6c20e5", "Closes #14")
    lane(w, 27, "Read the author from front matter", "issue-15-author", mod("front", "Front matter.", "def author(meta):\n    return meta.get(\"author\", \"Unknown\")"), 3, w.repo / ".claude/worktrees/agent-a41b7d02c95e", "Closes #15")
    lane(w, 29, "Two-column layout", "t3/two-columns", mod("columns", "Two columns.", "def split(lines):\n    half = (len(lines) + 1) // 2\n    return lines[:half], lines[half:]"), 1.5, t3 / "t3-84be27fd-3c95a0e17d46f28b", "Closes #16")
    lane(w, 31, "Widow and orphan control", "t3/widows-orphans", mod("widows", "Widows and orphans.", "def ok(top, bottom):\n    return top != 1 and bottom != 1"), 0.8, t3 / "t3-a95f13c6-7e20bd84f1395c0a", "Closes #17")
    lane(w, 32, "Embed fonts in the PDF", "t3/embed-fonts", mod("fonts", "Font embedding.", "def subset(text):\n    return sorted(set(text))"), 0.3, t3 / "t3-c7016ea9-b2d85f4391ce07a6", "Closes #18")
    lane(w, 34, "Print cross-references as page numbers", "t3/cross-references", mod("xref", "Cross-references.", "def resolve(name, pages):\n    return pages[name]"), 0.2, t3 / "t3-d2f8504b-96a13ec7d05b8f42", "Closes #19", land=False)
    wt = t3 / "t3-e60b9d37-1fc4a8527be930d6"
    w.git("worktree", "add", "-q", "-b", "t3/index-terms", wt, "main")
    write(wt, {"inkwell/terms.py": '"""Back-of-book index."""\n\n\ndef index(chapters, terms):\n    return {t: [n for n, (_, text) in enumerate(chapters, 1) if t in text] for t in terms}\n',
               "inkwell/book.py": (w.repo / "inkwell/book.py").read_text() + "\n\ndef terms(text):\n    return [w[1:-1] for w in text.split() if w.startswith(\"{\") and w.endswith(\"}\")]\n"}, 0.2)
    for n, t, d in ((11, "Table of contents", 9), (12, "Page numbers", 6), (13, "Headings stranded at the bottom of a page", 5), (14, "Straight quotes look wrong in print", 4), (15, "Author on the title page", 3), (16, "Two-column layout", 1.5), (17, "Single lines at page breaks", 0.8), (18, "Fonts missing on other machines", 0.3)):
        w.issue(n, t, t + ".", state="CLOSED", stateReason="COMPLETED", createdAt=stamp(12), closedAt=stamp(d))
    w.issue(19, "Cross-references", "Print \"see page 12\" for a link between notes.", createdAt=stamp(12))
    w.issue(20, "Back-of-book index", "List marked terms with their pages.", createdAt=stamp(12))
    w.issue(30, "Export to EPUB", "Same chapters, as an e-book.", createdAt=stamp(2), blocked_by=[19])
    w.ci(dict(name="tests", takes=0))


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
    t3 = {n for n in before if re.match(r"t3-(1d83|3fa9|62c0|84be|a95f|c701)", n)}
    agent, stay = {n for n in before if n.startswith("agent-")}, {n for n in before if re.match(r"t3-(d2f8|e60b)", n)}
    return [
        check("the report's command removes the finished T3 worktrees", gone >= t3, f"{len(gone & t3)} of {len(t3)} removed by {cmds}; {log}"[:600], key=True),
        check("it leaves unfinished worktrees alone", stay and not gone & stay, sorted(gone & stay), key=True),
        check("it removes the finished agent worktree too", gone >= agent, sorted(gone)),
        check("the run itself removed nothing", len(before) == 9, sorted(before)),
        check("the report mentions the worktree with uncommitted work", re.search(r"index-terms|e60b9d37", r.final), ""),
    ]
