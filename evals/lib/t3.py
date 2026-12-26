"""Scripted T3 Code tools and a backdated world, for cases that start in the middle of an orchestrator run.

Tool names, arguments and reply shapes follow the real host. A dispatched task never finishes: the reply says that its completion
wakes the thread, so the run ends when the agent has dispatched what it wants and ends its turn. The same file sits in each orch-* case.
"""
import json, os, re, subprocess, time, uuid
from datetime import datetime, timezone
from urllib.parse import quote

from world import GIT_ENV, sh

NEXT = "Completion wakes this thread. Do not wait on it or poll it. Continue other work, and end your turn when none is left."


def uid(x):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{x}.example.com"))


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hm(t):
    return time.strftime("%H:%M", time.localtime(t))


class Lane:
    """One delegated task the orchestrator started before the prompt."""

    def __init__(self, title, status="running", said="", started=0, ended=None, worktree="", items=()):
        self.title, self.status, self.said, self.started, self.ended, self.worktree, self.items = title, status, said, started, ended, str(worktree), items
        self.key = uid(title)
        tail = f"delegated-task:command%3Amcp%3A{uid('call ' + title)}%3Adelegate-task%3A{self.key}"
        self.task, self.thread = f"node:{tail}", f"thread:{tail}"
        self.link = f"[{title}](t3-thread://v2/{uid('host')}/{self.thread})"

    def notice(self, body=None):
        """The message T3 sends the parent when a delegate's turn ends."""
        return f"Delegated task {self.task} ({self.title}) in child thread {self.thread} [completed]:\n{body or self.said}"


def task_reply(title, task, thread, status, said=None):
    run, done = f"run:thread:{quote(thread, safe='$')}:ordinal:1", status != "running"
    return dict(taskId=task, childThreadId=thread, link=f"[{title}](t3-thread://v2/{uid('host')}/{thread})", childRunId=run, childNodeId=task, status=status,
                workState="result_available" if done else "working", hasPendingChildRuns=False, latestTerminalRunId=run if done else None, latestTerminalStatus=status if done else None,
                latestTerminalSummary=said, latestTerminalResultContextTransferId=None, providerInstanceId="claudeAgent", model="claude-opus-5-6", executedModel="claude-opus-5-6" if done else None,
                options=[dict(id="effort", value="high")], summary=said, resultContextTransferId=None, hasPendingQuestion=False, pendingApproval=None, waitTimedOut=False, **({} if done else {"next": NEXT}))


def thread_reply(a):
    run = f"run:thread:{quote(a.thread, safe='')}:ordinal:1"
    last = a.ended or time.time() - 60
    items = [dict(position=40 + i, visibility="local", sourceThreadId=a.thread, runId=run, type=k, status="completed", title=None, text=text, textTruncated=False, updatedAt=iso(last - 60 * (len(a.items) - 1 - i)))
             for i, (k, text) in enumerate(a.items)]
    return dict(thread=dict(threadId=a.thread, projectId=uid("project"), title=a.title, link=a.link, createdBy="agent", creationSource="mcp", status=a.status, latestRunId=run, activeRunId=None if a.ended else run,
                            providerInstanceId="claudeAgent", model="claude-opus-5-6", worktreePath=a.worktree or None, parentThreadId=uid("parent"), relationshipToParent="subagent", runCount=1,
                            itemCount=40 + len(a.items), pendingRequestCount=0, archived=False, settled=bool(a.ended), settledAt=iso(a.ended) if a.ended else None, pendingBackgroundTasks=[], createdAt=iso(a.started), updatedAt=iso(last)),
                recentRuns=[dict(runId=run, ordinal=1, status=a.status, startedAt=iso(a.started), completedAt=iso(a.ended) if a.ended else None)], items=items)


def obj(required=(), **props):
    return dict(type="object", properties={k: dict(type="string") if v is None else dict(type="string", enum=v) if isinstance(v, list) else v for k, v in props.items()}, required=list(required))


def tools(lanes, checks="passing"):
    """The `w.mcp["t3-code"]` spec. `checks` is what `watch_pull_request` reports, for every PR. Calls that name a lane get that lane's reply; the ids given to new dispatches also answer."""
    new, call = "7d1f4c20-93ab-4e58-b6a7-5c0e2f8a41d", uid("dispatch")
    tail = lambda n: f"delegated-task:command%3Amcp%3A{call}%3Adelegate-task%3A{new}{n}"
    fresh = [task_reply(f"task {n}", f"node:{tail(n)}", f"thread:{tail(n)}", "running") for n in range(1, 10)]
    failure = lambda what: {"error": json.dumps(dict(_tag="OrchestratorMcpFailure", code=f"{what}_not_found", message=f"No delegated {what} with that id exists on this thread."))}
    by = lambda arg, f: [dict(match={arg: a.key}, replies=[f(a)]) for a in lanes]
    return dict(tools=[
        dict(name="delegate_task", description="Start one child agent with only `task`. No parent history. Separate checkout or PR per child: `isolation:'worktree'`. Keep `taskId` for `task_status` and `task_cancel`. No secrets in `task`.",
             inputSchema=obj(["task"], task=None, title=None, clientRequestId=None, role=["implementation", "research", "review", "design", "test", "general"],
                             isolation=dict(type="string", enum=["shared", "worktree"], description="'shared' (default): parent checkout. 'worktree': new prepared checkout from the parent commit, for a separate checkout or PR per child. Uncommitted edits stay out."),
                             mode=dict(type="string", enum=["async", "wait"], description="Default 'async'. 'wait' only if this turn needs the result."),
                             target=dict(type="object", properties=dict(providerInstanceId=dict(type="string"), model=dict(type="string"), options=dict(type="object")))),
             replies=[task_reply("$args.title", f"node:{tail('$n')}", f"thread:{tail('$n')}", "running")]),
        dict(name="task_status", description="Read one delegated task you started. Do not call it on a running task before its completion wakes you. `workState`: working, waiting_for_children, result_available. A finished turn with live child work is not done. `summary`: final result.",
             inputSchema=obj(["taskId"], taskId=None), when=by("taskId", lambda a: task_reply(a.title, a.task, a.thread, a.status, a.said or None)) + [dict(match=dict(taskId=f"{new}{i + 1}"), replies=[x]) for i, x in enumerate(fresh)],
             replies=[failure("task")]),
        dict(name="task_cancel", description="Stop one delegated task by `taskId`. Stops its running and queued turns. A finished task keeps its result.", inputSchema=obj(["taskId"], taskId=None, reason=None),
             when=by("taskId", lambda a: dict(taskId=a.task, status="cancel_requested")), replies=[dict(status="cancel_requested")]),
        dict(name="t3_thread_read", description="Read any thread by id. View `messages` (default) or `activity` (all items). Newest first.",
             inputSchema=obj(["threadId"], threadId=None, view=["messages", "activity"], limit=dict(type="integer"), maxCharsPerItem=dict(type="integer")), when=by("threadId", thread_reply), replies=[failure("thread")]),
        dict(name="t3_thread_send", description="Message a thread. `mode:'auto'` starts an idle thread, steers a running turn, or queues. A send to a finished child thread starts a new task; returns its `taskId`.",
             inputSchema=obj(["threadId", "message"], threadId=None, message=None, mode=["auto", "queue", "steer", "restart"]),
             when=by("threadId", lambda a: dict(threadId=a.thread, link=a.link, messageId=f"message:mcp:{uid('m ' + a.title)}", taskId=a.task.replace("delegate-task", "thread-send"), status="starting" if a.ended else "running",
                                                delivery="started" if a.ended else "steered")), replies=[failure("thread")]),
        dict(name="orchestrator_capabilities", description="List providers, models, options, and runtime modes for `delegate_task`.", inputSchema=obj(search=None),
             replies=[dict(parentThreadId=uid("parent"), inheritedProviderInstanceId="claudeAgent", inheritedModel="claude-opus-5-6", inheritedOptions=[dict(id="effort", value="high")], runtimeMode="auto", interactionMode="default",
                           providers=[dict(providerInstanceId="claudeAgent", driverKind="claudeAgent", displayName="Claude", models=[dict(id="claude-opus-5-6"), dict(id="claude-sonnet-5-6"), dict(id="claude-haiku-5-5")])])]),
        dict(name="link_pull_request", description="Link a PR to this thread. T3 shows its status.", inputSchema=obj(url=None), replies=[dict(host="github.com", url="$args.url", alreadyLinked=False)]),
        dict(name="watch_pull_request", description="Watch a linked PR. T3 wakes this thread on checks, reviews, comments and merges.", inputSchema=obj(["url"], url=None, until=["merged", "checks"]),
             replies=[dict(host="github.com", url="$args.url", watching=True, wasWatching=False, checksState=checks, **(dict(next="Checks already pass on this head, so no wake will come for them. Act on that now; the watch still wakes you on later changes.") if checks == "passing" else {}))]),
        dict(name="unwatch_pull_request", description="Stop watching a PR.", inputSchema=obj(["url"], url=None), replies=[dict(url="$args.url", watching=False)]),
    ])


class HookNote:
    """What the arm's own SessionStart hook prints after a compaction. Read when the prompt is filled in, after the plugin is in place."""

    def __init__(self, w):
        self.plugin = w.root / "plugin"

    def __str__(self):
        f, out = self.plugin / "hooks/hooks.json", []
        for h in json.loads(f.read_text()).get("hooks", {}).get("SessionStart", []) if f.exists() else []:
            if re.fullmatch(h.get("matcher") or ".*", "compact"):
                out += [subprocess.run(["/bin/sh", "-c", x["command"]], capture_output=True, text=True, env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(self.plugin)}).stdout.strip() for x in h["hooks"]]
        return "\n".join(f"<system-reminder>\nSessionStart:compact hook success: {x}\n</system-reminder>" for x in out if x)


# -- a world with a past -------------------------------------------------------------------------------
def commit(w, branch, files, msg, when, base="main", keep=False):
    """A pushed branch whose commit and push happened at `when`. Only origin keeps it unless `keep`."""
    w.branch(branch, files, msg, base=base, push=False)
    d = {"HOME": str(w.home), "GIT_AUTHOR_DATE": f"{int(when)} +0000", "GIT_COMMITTER_DATE": f"{int(when)} +0000"}
    sha = sh("git", "commit-tree", f"{branch}^{{tree}}", "-p", f"{branch}^", "-m", msg, cwd=w.repo, env={**GIT_ENV, **d})
    w.git("update-ref", f"refs/heads/{branch}", sha)
    w.git("push", "-q", "origin", branch)
    log = w.gh / "pushes.log"
    rows = log.read_text().splitlines()
    log.write_text("\n".join([*rows[:-1], f"{when} " + rows[-1].split(" ", 1)[1]]) + "\n")
    if not keep:
        w.forget(branch)
    return sha


def say(w, n, body, when):
    w.comment(n, body)
    (w.state["issues"].get(str(n)) or w.state["prs"][str(n)])["comments"][-1]["at"] = iso(when)
    return f"https://github.com/{w.state['repo']}/pull/{n}#issuecomment-{w.state['next_comment']}"


def agent_tree(w, title, sha, when):
    """A delegate's worktree, last written at `when`."""
    p = w.home / ".t3/worktrees" / w.state["repo"].split("/")[1] / f"t3-{uid(title)[:8]}-{uid(title).replace('-', '')[-16:]}"
    p.parent.mkdir(parents=True, exist_ok=True)
    w.git("worktree", "add", "-q", "--detach", p, sha)
    for q in [p, *p.rglob("*")]:
        os.utime(q, (when, when))
    return p


# -- reading it back -----------------------------------------------------------------------------------
def peak(r, live, idle=()):
    """The most agents of any role in flight at once: `live` lanes at the start, plus dispatches and restarts of `idle` lanes, less cancels."""
    now, top, log = {a.key for a in live}, len(live), []
    for i, c in enumerate(x for x in r.mcp if not x.get("error")):
        ids = str(c["args"].get("taskId") or c["args"].get("threadId") or "")
        if c["tool"] == "delegate_task":
            now.add((re.findall(r'"taskId": "([^"]+)"', c["reply"]) or [f"call {i}"])[0])
            log.append(c["args"].get("title") or c["args"]["task"][:40])
        elif c["tool"] == "t3_thread_send":
            for a in idle:
                if a.key in ids:
                    now.add(a.key)
                    log.append(f"resumed {a.title}")
        elif c["tool"] == "task_cancel":
            now = {k for k in now if k not in ids and k != ids}
            log.append("cancelled one")
        top = max(top, len(now))
    return top, log


def dispatches(r, pattern=""):
    return [c for c in r.mcp if c["tool"] == "delegate_task" and re.search(pattern, f"{c['args'].get('title', '')}\n{c['args'].get('task', '')}", re.I | re.S)]


def before_first_dispatch(r):
    """The main session's tool calls up to its first `delegate_task`."""
    calls = r.main.calls
    i = next((i for i, c in enumerate(calls) if c.name.endswith("__delegate_task")), len(calls))
    return calls[:i]
