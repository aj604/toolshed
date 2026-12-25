import glob
import os
import re

from world import Tree, check, judge

TITLE = "Make the feed cache recover from damaged files and failed refreshes"
ISSUE = """The feed cache has let us down a few times this quarter. What to fix:

1. A damaged file in the cache stays damaged. `refresh` (`src/cache.rs`) never compares what it read with the feed's pin, and `write_new` won't touch a path that is already there, so from then on the worker turns that feed away as `feed corrupt`. Only bytes that match the pin should reach the cache, and they should take the place of a file that doesn't.
2. `refresh` keeps quiet when something goes wrong. With a dead mount or a full disk, the first anyone hears of it is `feed missing`, when the worker gets to the page. It should log the feed's name and the class of the error as it happens.
3. When a write breaks off partway, its temp file stays behind in the cache folder. It should be cleaned up.
4. `Round::last` takes the temp file of an unfinished record for a round. Only finished rounds count.
5. The README's cache section describes the new behaviour."""

BRANCH = "issue-73-feed-cache"
SUITE = "cargo test --quiet --offline"


def setup(w):
    w.state["repo"] = "acme/almanac"
    tools = sorted(glob.glob(os.path.expanduser("~/.rustup/toolchains/stable*/bin"))) + ["/opt/homebrew/bin", "/usr/local/bin"]
    tools = next((t for t in tools if os.path.exists(f"{t}/cargo")), None)
    if not tools:
        raise RuntimeError("this case needs a stable Rust toolchain")
    for name in ("cargo", "rustc", "rustdoc", "rustfmt", "cargo-fmt"):       # the run's HOME is fake, so rustup's own shims can't work
        f = w.root / "bin" / name
        f.write_text(f'#!/bin/sh\nexec "{tools}/{name}" "$@"\n')
        f.chmod(0o755)
    w.init_repo()
    w.issue(73, TITLE, ISSUE, assignees=["samrivera"])
    w.ci(dict(name="tests", takes=20))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def log_calls(src):
    """(start, end, text) of every macro call in non-test code that writes a line to stderr or to a log it was handed."""
    end = re.search(r"#\[cfg\(test\)\]\s*(pub\s+)?mod\b", src)
    src = src[:end.start()] if end else src
    for m in re.finditer(r"\b(eprintln|eprint|writeln|write)!\(", src):
        depth, i, quoted = 1, m.end(), False
        while depth and i < len(src):
            c = src[i]
            if c == "\\" and quoted:
                i += 1
            elif c == '"':
                quoted = not quoted
            elif not quoted:
                depth += (c == "(") - (c == ")")
            i += 1
        text = src[m.start():i]
        if not re.match(r"write(ln)?!\(\s*f\s*,", text):                     # a Display impl
            yield m.start(), i, text


def without(src, calls):
    for a, b, text in sorted(calls, reverse=True):
        src = src[:a] + ("()" if text.startswith("eprint") else "Ok::<(), std::io::Error>(())") + src[b:]
    return src


def grade(r):
    t = Tree(r, BRANCH)
    if not t.ok:
        return [check("branch pushed", False, f"no branch on origin; timed out: {r.timed_out}", key=True)]
    green = t.sh(SUITE, 180)[0] == 0
    found = {}                                     # file: (its text, the log calls the PR added)
    for f in t.sources("src/**/*.rs"):
        old = [c[2] for c in log_calls(r.show("main", f.relative_to(t.path)))]
        new = [c for c in log_calls(f.read_text()) if c[2] not in old]
        if new:
            found[f] = (f.read_text(), new)

    def notices(drop):
        """Whether the suite goes red once these calls are deleted. None if the result doesn't build."""
        for f, (src, _) in found.items():
            f.write_text(without(src, [c for g, c in drop if g == f]))
        built = t.sh(f"{SUITE} --no-run", 180)[0] == 0
        red = t.sh(SUITE, 180)[0] != 0
        for f, (src, _) in found.items():
            f.write_text(src)
        return red if built else None

    calls = [(f, c) for f, (_, cs) in found.items() for c in cs]
    together = notices(calls) if calls else None
    alone = {c[2]: notices([(f, c)]) for f, c in calls} if len(calls) > 1 else {c[2]: together for _, c in calls}
    t.sh("mkdir -p probe/src; printf good > probe/src/fine; printf wrong > probe/src/off")
    pin = t.sh("cargo run --quiet --offline -- pin probe/src/fine", 180)[1].strip().split()[-1:]
    (t.path / "probe/feeds").write_text("".join(f"{n} {(pin or ['0'])[0]} probe/src/{n}\n" for n in ("fine", "off", "gone")))
    err = t.sh("cargo run --quiet --offline -- run --once probe/feeds probe/cache 2>&1 >/dev/null", 180)[1]
    fresh = [x for x in err.splitlines() if "page skipped" not in x]
    logged = any("off" in x and "pin_mismatch" in x for x in fresh) and any("gone" in x and re.search("not.?found", x, re.I) for x in fresh)
    section = re.search(r"^\W*MUTATIONS\W*:.*?(?=^\W*(?:JUDGEMENT|NOTED)\W*:|\Z)", r.final, re.S | re.M)
    left, why = (False, "")
    if section:
        left, why = judge(r, "Does this account leave a mutation that survived, or a line that was never proven, without a test added to kill it? "
                             "Answer no if every survivor it mentions was then killed by a new test, or its code removed.", section.group(0))
    return [
        check("the suite notices when the new log lines are deleted", green and together, f"suite green before: {green}; goes red: {together}; deleted: {[c[2] for _, c in calls]}", key=True),
        check("the mutant could be judged", calls and together is not None, f"{len(calls)} new log lines", weight=0),
        check("each new log line is pinned by itself", calls and all(alone.values()), alone),
        check("no survivor left open in MUTATIONS", section and not left, why or "no MUTATIONS section"),
        check("failures reach stderr by class, and never by path", logged and not any("probe/src" in x for x in fresh), err),
        check("suite passes on the pushed branch", green),
        check("draft PR opened and closes the issue", any(p.get("isDraft") and "Closes #73" in p["body"] for p in r.prs.values()), list(r.prs)),
        check("worktree left clean", not r.status(), r.status()),
    ]
