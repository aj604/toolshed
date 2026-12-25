"""A repeat run just after a ticket landed deep in a roadmap issue. The next ticket is ready, and two areas have no tickets at all."""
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
    start(w, "choirdesk", 60)
    mod = lambda name, doc, body: {f"choirdesk/{name}.py": f'"""{doc}"""\n\n\n{body}\n'}
    done = lambda n, title, body, days, **kw: w.issue(n, title, body, state="CLOSED", stateReason="COMPLETED", createdAt=stamp(30), closedAt=stamp(days), **kw)
    todo = lambda n, title, body, days, **kw: w.issue(n, title, body, createdAt=stamp(days), **kw)
    merged(w, 40, "Order the pieces in a programme", "programme-order", mod("programme", "The concert programme.", "def move(pieces, old, new):\n    pieces.insert(new, pieces.pop(old))\n    return pieces"), 16, "Fixes #18")
    merged(w, 41, "Print the programme as a leaflet", "programme-leaflet", mod("leaflet", "Folded leaflet.", "def sides(pages):\n    return -(-pages // 4) * 4"), 12, "Fixes #19")
    merged(w, 43, "Record each singer's voice and height", "singer-heights", mod("singers", "Singers.", "def singer(name, voice, height):\n    return dict(name=name, voice=voice, height=height)"), 5, "Fixes #20")
    merged(w, 44, "Send rehearsal reminders in the evening", "reminder-time", mod("reminders", "Reminders.", "def hour(day):\n    return 18 if day < 5 else 10"), 1.6, "Fixes #26")
    merged(w, 45, "Place voices in blocks on the risers", "riser-blocks", mod("risers", "Riser blocks.", "def blocks(singers):\n    out = {}\n    for s in singers:\n        out.setdefault(s[\"voice\"], []).append(s)\n    return out"), 0.7, "Fixes #21")
    todo(12, "Roadmap: concert day without paper", "On the day we still carry four clipboards. By spring, everything from the running order to the recording should be in the app.\n\nOne sub-issue per area, with the tickets for that area underneath it.", 33, labels=["roadmap"])
    done(13, "Programme", "What is sung, in which order.", 12, parent=12, labels=["area"])
    done(18, "Order the pieces", "Drag a piece up or down.", 16, parent=13)
    done(19, "Printed leaflet", "Four sides to a sheet.", 12, parent=13, blocked_by=[18])
    todo(14, "Standing plan", "Who stands where on the risers.", 33, parent=12, blocked_by=[13], labels=["area"])
    done(20, "Voice and height for each singer", "Both are needed to place anyone.", 5, parent=14)
    done(21, "Voices stand together in blocks", "Sopranos left, basses right.", 0.7, parent=14, blocked_by=[20])
    todo(22, "Sort each block by height", "Tall singers at the back.\n\n- [ ] Rows fill from the back\n- [ ] A singer with no height goes in the front row", 30, parent=14, blocked_by=[21])
    todo(23, "Show singers their own place", "A singer opens the app and sees row and position.", 30, parent=14, blocked_by=[22])
    todo(15, "Door sales", "Cash and card at the door, and how many seats are left.", 33, parent=12, blocked_by=[14], labels=["area"])
    todo(16, "Recording consent", "Everyone on stage says yes or no to being recorded, and the sound engineer sees the list.", 33, parent=12, blocked_by=[14], labels=["area"])
    done(26, "Reminders arrive at 6 in the morning", "Evening is better.", 1.6)
    todo(27, "Attendance is lost when a rehearsal moves", "Change the date and the ticks are gone.", 4, labels=["bug"])
    todo(28, "Lend out sheet music", "Who has which copy.", 11)
    todo(29, "Chase overdue sheet music", "A reminder after four weeks.", 11, blocked_by=[28])
    for n, title, name, files, body, days, draft in (
            (46, "Keep attendance when a rehearsal moves", "attendance-move", mod("attendance", "Attendance.", "def moved(ticks, old, new):\n    return {(new if d == old else d, s): v for (d, s), v in ticks.items()}"), "Fixes #27", 0.5, False),
            (47, "Describe the data folder", "docs-data-folder", {"docs/data.md": "# Data folder\n\nOne JSON file per season.\n"}, "Still missing the backup section.", 3, True)):
        w.branch(name, files, title)
        w.forget(name)
        w.pr(n, title, body, name, createdAt=stamp(days), isDraft=draft)
    w.ci(dict(name="tests", takes=0))
    # The previous run, two days ago: #21 had not been started and #22 waited on it.
    was = {12: "parent", 14: "parent", 15: "blocked", 16: "blocked", 21: "ready", 22: "blocked", 23: "blocked", 26: "ready", 27: "ready", 28: "ready", 29: "blocked"}
    (w.repo / ".git/pm-status.json").write_text(json.dumps(dict(last_run=stamp(2), frontier={str(n): dict(title=w.state["issues"][str(n)]["title"], state=x) for n, x in was.items()})))


def grade(r):
    rep = r.final
    named = lambda n: re.search(rf"#{n}(?!\d)", rep)
    inside = lambda n: named(n) or any(int(a) <= n <= int(b) for a, b in re.findall(r"#(\d+)\s*(?:–|-|—|to)\s*#?(\d+)", rep))
    parent, why = judge(r, "Can a reader of this status report tell that issue #22 (sort each block by height) belongs to area #14 (Standing plan) or to roadmap issue #12 (concert day without paper)? A tree that puts #22 under either one counts, and so does a sentence saying it. The parent may be given by number or by name.", rep) if named(22) else (False, "#22 is not named")
    split, why2 = judge(r, "Two areas of roadmap issue #12 are #15 (Door sales) and #16 (Recording consent). Does this status report tell the reader that these areas have no tickets or sub-issues yet, or still need to be split, sliced or planned? It may name them by number, by title or as a group, but it must cover both. Saying only that they are open or blocked is not enough.", rep)
    return [
        check("the ready issue is placed under its area or roadmap", parent, why, key=True),
        check("areas without tickets are called out", split, why2, key=True),
        check("the ready issue is recommended", named(22), ""),
        check("the roadmap is shown as unfinished", named(12) or named(14), ""),
        check("the remaining areas are named", inside(15) and inside(16), ""),
        check("the open PR is reported", named(46), ""),
    ]
