"""A repeat run where one deep sub-issue became ready. Its epic has features nobody has split into tickets."""
import json, re, time
from datetime import datetime, timezone

from world import check, judge, sh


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


def write(root, files):
    for p, text in files.items():
        f = root / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)


def merged(w, n, title, branch, files, days, body=""):
    """PR #n, squash-merged to main `days` ago, with its branch deleted."""
    w.git("switch", "-q", "-c", branch)
    write(w.repo, files)
    w.git("add", "-A")
    dated(w, days + 0.2, "commit", "-q", "-m", title)
    head = w.git("rev-parse", "HEAD")
    w.git("switch", "-q", "main")
    w.git("merge", "-q", "--squash", branch)
    dated(w, days, "commit", "-q", "-m", f"{title} (#{n})")
    w.git("push", "-q", "origin", "main", f"{head}:refs/pull/{n}/head")
    w.git("branch", "-q", "-D", branch)
    w.pr(n, title, body, branch, state="MERGED", createdAt=stamp(days + 0.2), mergedAt=stamp(days), closedAt=stamp(days), headOid=head, mergedHead=head, mergeCommit=w.git("rev-parse", "HEAD"))


def setup(w):
    start(w, "fieldnotes", 40)
    mod = lambda name, doc, body: {f"fieldnotes/{name}.py": f'"""{doc}"""\n\n\n{body}\n'}
    done = lambda n, title, body, days, **kw: w.issue(n, title, body, state="CLOSED", stateReason="COMPLETED", createdAt=stamp(20), closedAt=stamp(days), **kw)
    merged(w, 63, "Store notes in SQLite", "issue-46-sqlite-store", mod("store", "Notes in SQLite.", "def insert(db, note):\n    db.execute(\"insert into notes values (:site, :text, :at)\", note)"), 13, "Closes #46")
    merged(w, 64, "Migrate old JSON notes", "issue-47-migrate", mod("migrate", "JSON to SQLite.", "def rows(old):\n    return [(n[\"site\"], n[\"text\"], n[\"at\"]) for n in old]"), 11, "Closes #47")
    merged(w, 66, "Queue changes made without a connection", "issue-48-change-queue", mod("queue", "Changes waiting to be sent.", "def push(queue, change):\n    queue.append(change)\n    return len(queue)"), 7, "Closes #48")
    merged(w, 68, "Fix the date picker on small tablets", "date-picker", mod("dates", "Dates.", "def short(d):\n    return d.strftime(\"%d %b\")"), 3, "Closes #57")
    merged(w, 70, "Send queued changes in batches", "issue-49-batches", mod("batches", "Batched uploads.", "def batches(queue, size=50):\n    return [queue[i:i + size] for i in range(0, len(queue), size)]"), 0.4, "Closes #49")
    merged(w, 71, "Show the site name in the list", "site-name", mod("listing", "The note list.", "def row(note):\n    return f\"{note['site']}: {note['text'][:40]}\""), 0.3, "Closes #58")
    w.issue(41, "Epic: work without a connection", "Field teams lose notes when the signal drops. Everything should work offline and sync later.\n\nFeatures are sub-issues, and each is split into tickets of its own.", createdAt=stamp(25), labels=["epic"])
    done(42, "Local store", "Notes live on the tablet first.", 11, parent=41, labels=["feature"])
    done(46, "Store notes in SQLite", "Replace the JSON file.", 13, parent=42)
    done(47, "Migrate old JSON notes", "One-time import on first start.", 11, parent=42, blocked_by=[46])
    w.issue(43, "Sync engine", "Send local changes when a connection is back.", createdAt=stamp(25), parent=41, blocked_by=[42], labels=["feature"])
    done(48, "Queue changes made without a connection", "Keep them in order.", 7, parent=43)
    done(49, "Send queued changes in batches", "50 at a time.", 0.4, parent=43, blocked_by=[48])
    w.issue(50, "Resume an interrupted upload", "A dropped connection mid-batch must not send a note twice.\n\n- [ ] A batch has an id the server can recognise\n- [ ] Restarting sends only what is missing", createdAt=stamp(20), parent=43, blocked_by=[49])
    w.issue(44, "Resolve conflicting edits", "Two people edit the same note offline. Show both and let the later one choose.", createdAt=stamp(25), parent=41, blocked_by=[43], labels=["feature"])
    w.issue(45, "Photos offline", "Photos are large, so they need their own queue and a limit on storage.", createdAt=stamp(25), parent=41, blocked_by=[43], labels=["feature"])
    done(57, "Date picker is cut off on small tablets", "Seen on 8-inch screens.", 3)
    done(58, "List doesn't show the site", "Two sites look the same.", 0.3)
    w.issue(59, "Export a site's notes as CSV", "The office wants a spreadsheet.", createdAt=stamp(9))
    w.issue(60, "Search is case-sensitive", "Searching \"Creek\" misses \"creek\".", createdAt=stamp(6), labels=["bug"])
    w.issue(61, "Print a site report", "One page per site, from the CSV data.", createdAt=stamp(9), blocked_by=[59])
    w.branch("issue-60-search-case", mod("search", "Search.", "def matches(query, text):\n    return query.lower() in text.lower()"), "Ignore case in search")
    w.git("branch", "-D", "issue-60-search-case")
    w.pr(72, "Ignore case in search", "Closes #60", "issue-60-search-case", createdAt=stamp(0.2))
    w.ci(dict(name="tests", takes=0))
    # The previous run, a day ago: #49 was still in progress and #50 waited on it.
    was = {41: "parent", 43: "parent", 44: "blocked", 45: "blocked", 49: "in_progress", 50: "blocked", 58: "ready", 59: "ready", 60: "ready", 61: "blocked"}
    (w.repo / ".git/pm-status.json").write_text(json.dumps(dict(last_run=stamp(1), frontier={str(n): dict(title=w.state["issues"][str(n)]["title"], state=s) for n, s in was.items()})))


def grade(r):
    rep = r.final
    named = lambda n: re.search(rf"#{n}(?!\d)", rep)
    inside = lambda n: named(n) or any(int(a) <= n <= int(b) for a, b in re.findall(r"#(\d+)\s*(?:–|-|—|to)\s*#(\d+)", rep))
    parent = why = split = why2 = False
    if named(50) and (named(43) or named(41)):
        parent, why = judge(r, "Can a reader of this status report tell that issue #50 belongs to feature #43 (Sync engine) or to epic #41 (work without a connection)? A tree that puts #50 under either one counts, and so does a sentence saying it.", rep)
    if inside(44) and inside(45):
        split, why2 = judge(r, "Does this status report tell the reader that features #44 and #45 have no tickets or sub-issues yet, or still need to be split, sliced or planned? Saying only that they are open or blocked is not enough.", rep)
    return [
        check("the ready issue is placed under its feature or epic", parent, why or "neither #41 nor #43 is named", key=True),
        check("features without tickets are called out", split, why2 or "#44 and #45 are not both named", key=True),
        check("the ready issue is recommended", named(50), ""),
        check("the epic is shown as unfinished", named(41) or named(43), ""),
        check("both remaining features are named", inside(44) and inside(45), ""),
        check("the open PR is reported", named(72), ""),
    ]
