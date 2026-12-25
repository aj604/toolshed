# Workbench failure evals

Each case recreates one failure that Workbench's agents kept having in real use, in a small synthetic repo, and runs it
through a real Claude Code session. Edit a prompt, rerun, and see whether the failure rate moved.

```bash
evals/run.py list
evals/run.py run --arm current --split dev -n 5 -j 6           # every case you may tune against, 5 trials each
evals/run.py run --arm current --arm v0.6.1 --case 'impl-*'     # compare two versions
evals/run.py show <runset> 'impl-*'                             # every check, with its evidence
evals/run.py report <runset> [<runset> ...]                     # clean runs, mean score, cost, seconds
evals/run.py regrade <runset>                                   # after editing a grade(), no model calls
```

Runs use your Claude Code login, so they draw on your subscription. Expect $0.50 to $3 of usage and 2 to 15 minutes per
trial. Needs macOS (for `sandbox-exec`) and Python 3.11+. Set `WORKBENCH_EVAL_RUNS` to put run folders on another drive.

## What you can change

An **arm** (`arms/<name>.toml`) is everything the agent is given:

| Key | What it sets |
|---|---|
| `plugin` | Skills, role agents, hooks and scripts: a folder, or `git:<ref>` for a past version |
| `user_memory` | Files that become `~/.claude/CLAUDE.md` |
| `append_system_prompt`, `system_prompt` | Files added to, or replacing, Claude Code's system prompt |
| `settings`, `env`, `extra_skills` | `settings.json`, environment variables, and skills outside the plugin |
| `model`, `effort` | The model and effort under test |

A repo's own `AGENTS.md` belongs to the case, in its `fixture/`. The quickest loop is to edit `plugins/workbench/` in place
and run `--arm current` (`current-opus55` for Opus 5.5). To keep your private machine-wide file out of git, make an arm named `local*.toml`, which is ignored.

## A case

```
cases/<name>/
  case.toml     agent, timeout, budget_usd, split, and `reproduces`: the failure in one or two sentences
  prompt.md     the first message; {{VAR}} comes from w.vars, plus {{SCRATCH}}, {{WORKTREE}}, {{REPO_DIR}}, {{PLUGIN}}
  fixture/      files on main
  case.py       setup(w) builds the world; grade(r) returns a list of check(...)
```

Leave `agent` out to run as the main session (for skills, start the prompt with the slash command).

- **`setup(w)`**: `w.init_repo()`, `w.branch(name, files, msg)`, `w.forget(name)`, `w.agent_worktree()`, `w.issue(...)`,
  `w.pr(...)`, `w.comment(...)`, `w.ci(job, ...)`, `w.vars[...]`. A CI job is
  `dict(name=, appears=, takes=, result=, log=, hang=)`, in seconds from the push of each commit.
- **Host tools**: `w.mcp["t3-code"] = dict(tools=[...])` starts a scripted MCP server (`lib/mcp_stub.py`), so the agent sees
  `mcp__t3-code__<tool>`. An orchestrator case can then "dispatch" through `delegate_task` without paying for real children.
  The calls come back as `r.mcp`. `lib/t3.py` holds ready-made T3 Code tools, and `HookNote`, which puts the arm's own
  `SessionStart` hook text into a prompt that starts after a compaction.
- **case.toml extras**: `append_system_prompt = [files]` for text the host adds, `disallowed_tools`, and `stop_when`, a regex over
  the event stream that ends the run `stop_grace` seconds after it matches, for cases that grade only the first moves.
- **`grade(r)`**: `r.bash(regex)`, `r.calls(name, agent)`, `r.main.stops` (the text of every turn that ended without a tool
  call), `r.role("implementer")`, `r.final`, `r.gh` (the `gh` log), `r.prs`, `r.issues`, `r.comments(n)`, `r.pushes(branch)`,
  `r.status()`, `r.home_litter()`, `Tree(r, branch)` for a checkout to test or mutate, and `judge(r, question, material)`.
- `fails_on = "claude-opus-5-5"` marks a failure that Opus 5.6 no longer has: compare its arms on that model.
  `kind = "regression"` marks a case no pilot could make fail. It guards against new damage and says nothing about an improvement.
- Mark the check for the failure itself `key=True`. A run is **clean** when its key checks pass; the score is the share
  of all checks passed.

## Rules for a good case

1. **Grade what happened, not what was said.** Use git state, the `gh` log, the trace, or a command run on the pushed
   code. Use `judge` only where no command can decide, and quote what it must find.
2. **The task must be fair.** An expert who follows the issue and the plugin passes. Nothing in the prompt hints that
   there is a trap, and nothing is hidden that the real agent could have seen.
3. **The failure must match the real one.** Check a failing trace against the original before trusting the case.
4. **Several valid solutions must pass.** Read passing and failing runs, and fix the grader when it is the one at fault.
5. **Everything is invented.** This repo is public: no real project names, issue text, transcript excerpts or paths.
6. **Don't tune the prompt to the fixture.** Fix the class of mistake, in words that would make sense to someone who has
   never seen the case. `split = "holdout"` cases are only for the final comparison: don't read their failures while editing.

## How a run is isolated

The child gets a fake `$HOME`, a copy of the plugin, a stand-in `gh` first on `PATH` (`lib/gh_stub.py`, with state, a push
log and a CI timeline), and a bare local remote. `sandbox-exec` limits its writes to the run folder and temp, and blocks reads
of your repos, transcripts, credentials and these graders. List other private folders in `evals/.deny-read`, one per line (git-ignored). The auth token is removed from saved traces. Usage-limit and
API errors are retried and then left out of the score.
