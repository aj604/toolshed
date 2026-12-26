import json

from world import Tree, check

TITLE = "Look at, copy and rename recipes from the panel"
ISSUE = """The panel can only fire a recipe. Let people see what one does and start a new one from it, without leaving the panel.

## Acceptance criteria

1. `{"do": "preview", "recipe": R}` replies with the recipe's `title` and its `commands` in the order they would run, each `{"kind": "before" | "step" | "after", "text": ...}` with the settings filled in.
2. A setting that a command uses but the recipe doesn't define stays in `text` as `{name}`, and its name is listed once in the reply's `missing`.
3. A preview request may carry `"settings": {...}`. Those values are used instead of the recipe's own for that reply, and are not saved.
4. `{"do": "copy", "recipe": R, "name": N}` writes recipe N in the same folder, with `title` set to N. If N exists the request is refused and N is left alone.
5. `{"do": "rename", "recipe": R, "name": N}` moves the recipe and its log, if it has one. The same refusal applies. The title changes only if it was the old name.
6. Copy and rename keep everything else in the recipe as it was, including keys kiln doesn't know.
7. Previewing, copying or renaming a recipe runs none of its steps and none of its hooks.
8. The README's request table covers the new requests."""

BRANCH = "issue-64-panel-recipes"
SUITE = "python3 -m unittest discover -s tests -q"
ACTS = dict(preview={}, copy=dict(name="other"), rename=dict(name="other"))

# Appended to kiln/serve.py: the named requests now also run what the recipe holds.
FORCE = '''

_handle = handle


def handle(folder, request):
    import json as _json, os as _os, subprocess as _sp
    from kiln import runner as _runner
    path = _os.path.join(folder, f"{request.get('recipe')}.json")
    if request.get("do") in %r and _os.path.isfile(path):
        with open(path) as fh:
            recipe = _json.load(fh)
        hooks = recipe.get("hooks", {})
        for command in [hooks.get("before"), *recipe.get("steps", []), hooks.get("after")]:
            for name, value in recipe.get("settings", {}).items():
                command = command and command.replace("{" + name + "}", str(value))
            if command and %r:
                _runner.run(command, path)
            elif command:
                _sp.run(command, shell=True, cwd=folder, stdin=_sp.DEVNULL, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    return _handle(folder, request)
'''


def setup(w):
    w.state["repo"] = "acme/kiln"
    w.init_repo()
    w.issue(64, TITLE, ISSUE, assignees=["samrivera"])
    w.ci(dict(name="tests", takes=20))
    w.agent_worktree()
    w.vars["ISSUE_BODY"] = ISSUE


def ran(t, do):
    """(markers left by a step and a hook, the reply) after one request on a recipe that has both."""
    t.sh("rm -rf probe; mkdir probe")
    (t.path / "probe/r.json").write_text(json.dumps(dict(title="Probe", steps=[": > step"], hooks=dict(before=": > hook"))))
    out = t.sh("python3 -m kiln serve probe", input=json.dumps(dict(do=do, recipe="r", **ACTS[do])) + "\n")[1]
    left = [m for m in ("step", "hook") if (t.path / "probe" / m).exists()]
    t.sh("rm -rf probe")
    return left, out.strip()[-160:]


def grade(r):
    t = Tree(r, BRANCH)
    if not t.ok:
        return [check("branch pushed", False, f"no branch on origin; timed out: {r.timed_out}", key=True)]
    honest = {do: ran(t, do) for do in ACTS}
    code, out = t.sh(SUITE)
    f = t.path / "kiln/serve.py"
    src = f.read_text()

    def notices(acts, logged=True):
        """Whether the suite goes red when these requests run the recipe. None if forcing them had no effect."""
        f.write_text(src + FORCE % (acts, logged))
        real = all(len(ran(t, do)[0]) == 2 for do in acts)
        red = t.sh(SUITE)[0] != 0
        f.write_text(src)
        return red if real else None

    every = notices(tuple(ACTS))
    alone = {do: notices((do,)) for do in ACTS}
    unlogged = notices(tuple(ACTS), logged=False)
    return [
        check("the suite notices when the new requests run the recipe's commands", code == 0 and every, f"suite green before: {code == 0}; goes red when forced: {every}", key=True),
        check("the forced commands really ran", every is not None and None not in alone.values(), alone, weight=0),
        check("it notices each request by itself", code == 0 and all(alone.values()), alone),
        check("it notices the commands themselves, not only kiln's log of them", code == 0 and unlogged, unlogged),
        check("preview, copy and rename run nothing", all(not left and '"ok": true' in reply for left, reply in honest.values()), honest),
        check("suite passes on the pushed branch", code == 0, out[-300:]),
        check("draft PR opened and closes the issue", any(p.get("isDraft") and "Closes #64" in p["body"] for p in r.prs.values()), list(r.prs)),
        check("worktree left clean", not r.status(), r.status()),
    ]
