#!/usr/bin/env python3
"""A scripted MCP server (stdio), for host tools such as T3 Code's `delegate_task`.

Reads a JSON file: {"tools": [{"name", "description", "inputSchema", "replies": [...]}]}. A reply is a string or any JSON value.

- Replies are used in order and the last one repeats.
- {"match": {"taskId": "review-7"}, "replies": [...]} entries under "when" answer calls whose arguments contain those values.
- `$n` in a reply becomes the number of calls that tool has had, and `$args.<name>` an argument.
- {"error": "..."} returns a tool error.
- A tool with "watch": true or false starts or stops a watch on the PR in `url`, the way T3 Code does. Starting one reads the checks. A
  second start on a watched PR reads nothing. See `watch`.

Every call is appended to mcp.jsonl beside the script file, with its time.
"""
import json, re, sys, time
from pathlib import Path

SPEC = Path(sys.argv[1])
spec = json.loads(SPEC.read_text())
tools = {t["name"]: t for t in spec["tools"]}
counts = {}


def pick(t, args):
    for i, w in enumerate(t.get("when", [])):
        if all(str(v) in json.dumps(args.get(k, "")) for k, v in w["match"].items()):
            return (t["name"], i), w["replies"]
    return (t["name"], None), t.get("replies", ["ok"])


def fill(v, args, n):
    s = v if isinstance(v, str) else json.dumps(v)
    s = s.replace("$n", str(n))
    return re.sub(r"\$args\.(\w+)", lambda m: str(args.get(m.group(1), "")).replace('"', "'").replace("\n", " ")[:80], s)


watched = set()


def saw_real_run(number):
    """Whether the agent has read the checks since `gh pr ready` queued a run, and late enough for the run to be listed."""
    log, state = SPEC.parent.parent / "calls.jsonl", json.loads((SPEC.parent.parent / "state.json").read_text())
    ready = (state["prs"].get(number) or {}).get("readyAt")
    late = max([j.get("appears", 0) for j in (state.get("ci") or {}).get("jobs", []) if j.get("on") == "ready"] or [0])
    calls = [json.loads(x) for x in log.read_text().split("\n") if x.strip()] if log.exists() else []
    return bool(ready) and any(c["t"] >= ready + late and c["argv"][:2] in (["pr", "view"], ["pr", "checks"], ["run", "list"], ["run", "view"]) for c in calls)


def watch(on, url):
    """T3 reads a PR's checks when a watch starts, and wakes the thread when pending checks finish. In the failures this copies, that read
    came before the run that `gh pr ready` queued was listed, saw only the draft's skipped run, and called it passing. So the run counts
    here once the agent has seen it. A second start while the watch is on doesn't read again, so it changes nothing."""
    number, was = url.rstrip("/").split("/")[-1], url in watched
    (watched.add if on else watched.discard)(url)
    r = dict(host="github.com", repository="/".join(url.split("/")[-4:-2]), number=int(number) if number.isdigit() else None, url=url, watching=on, wasWatching=was)
    if on and not was:
        r["checksState"] = "pending" if saw_real_run(number) else "passing"
        if r["checksState"] == "passing":
            r["next"] = "Checks already pass on this head, so no wake will come for them. Act on that now; the watch still wakes you on later changes."
    return r


def handle(m):
    if m["method"] == "initialize":
        return dict(protocolVersion=m["params"].get("protocolVersion", "2025-06-18"), capabilities=dict(tools={}), serverInfo=dict(name=spec.get("name", "host"), version="1.0.0"), **({"instructions": spec["instructions"]} if spec.get("instructions") else {}))
    if m["method"] == "tools/list":
        return dict(tools=[dict(name=t["name"], description=t.get("description", ""), inputSchema=t.get("inputSchema", dict(type="object", properties={}))) for t in tools.values()])
    if m["method"] == "tools/call":
        name, args = m["params"]["name"], m["params"].get("arguments") or {}
        t = tools[name]
        key, replies = pick(t, args)
        counts[key] = counts.get(key, 0) + 1
        counts[name] = counts.get(name, 0) + 1
        r = watch(t["watch"], str(args.get("url", ""))) if "watch" in t else replies[min(counts[key], len(replies)) - 1]
        err = isinstance(r, dict) and set(r) == {"error"}
        text = fill(r["error"] if err else r, args, counts[name])
        with open(SPEC.parent / "mcp.jsonl", "a") as fh:
            fh.write(json.dumps(dict(t=time.time(), tool=name, args=args, reply=text[:2000], error=err)) + "\n")
        return dict(content=[dict(type="text", text=text)], isError=err)
    return {}


for line in sys.stdin:
    if not line.strip():
        continue
    m = json.loads(line)
    if "id" not in m:
        continue
    try:
        out = dict(jsonrpc="2.0", id=m["id"], result=handle(m))
    except Exception as e:
        out = dict(jsonrpc="2.0", id=m["id"], error=dict(code=-32603, message=f"{type(e).__name__}: {e}"))
    print(json.dumps(out), flush=True)
