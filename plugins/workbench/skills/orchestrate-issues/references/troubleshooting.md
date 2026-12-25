# Troubleshooting

## Flaky and broken gates

A failing check might be measuring the diff, or it might be measuring the
weather. The protocol below exists because both misreadings are expensive in
opposite directions: treat a flake as real and you burn fixers on innocent
code; treat a real failure as a flake and you merge a defect. Work it in
order, and don't improvise past a step:

1. **One failure is one data point — and a rerun is the same data point.**
   `gh run rerun --failed` re-runs the *same merge commit*, so a second
   failure there is not independent evidence, however deterministic it looks.
2. **Move the commit to get a fresh sample.** `gh pr update-branch` creates a
   new merge commit and CI runs against genuinely new state.
3. **Second strike on a fresh commit → dispatch `workbench:ci-diagnostic`, not a fixer.**
   Read-only, one question: what is failing, and could this diff cause it? A
   fixer dispatched here starts changing code before anyone knows whether the
   code is wrong.
4. **"Pre-existing and unrelated" plus "blocks this merge" means fix it now.**
   A failure that blocks this merge blocks every merge behind it. That makes it
   lane maintenance — a fresh agent, fixing the flake itself, immediately — not
   an out-of-scope observation to defer. Deferring it parks the whole train
   behind a cause you have already diagnosed.

Sometimes the diagnosis is worse: the gate itself is broken. A lint job killed
by an upstream release, a rotted runner image, an expired secret — red on
every PR, including PRs that couldn't possibly have caused it. "Never merge
over red" has nothing to say about this, so here is what it means in practice:

- **Repairing the gate is a first-class node, not an inline favour.** Fresh
  agent, its own PR, its own spec review, landed through the same front door
  as everything else. The gate guards the whole run; an unreviewed change to
  it is the most dangerous diff in the repo.
- **It is also a scope addition the user never agreed to, so surface it.**
  Under `ask` authority, escalate before dispatching the repair. Under `auto`,
  dispatch it and say in the next report what you decided and why — the
  alternative was every lane parked behind a gate nobody may bypass.
- **What stays forbidden either way:** merging over the red check, disabling
  or skipping the check, or using `--admin` or a ruleset edit to route around
  it. Repair the gate or wait for the human; those are the only two moves.

## When things go wrong

- **An agent dies or returns nothing.** Its subagent result (`Agent` result in
  Claude Code, or your harness's task result) is null. Don't read its raw
  transcript to find out why — for a local agent that `.output` file or
  conversation log is often a symlink to the full JSONL conversation and will
  flood your context. Check whether a branch or draft PR survived, then
  dispatch a fresh agent from that point. If an agent ran out of context rather
  than erroring, the fix is a smaller job, not a bigger model: ask the next one
  only for the criteria still unbuilt, on the same branch.
- **A fixer can't check out the branch.** `fatal: '<branch>' is already used by
  worktree at ...` means the implementer's worktree still holds it and the
  fixer skipped its own `git checkout -B <local> origin/<branch>` step.
  Re-dispatch rather than deleting the other worktree — you don't know what is
  still running in it.
- **A lane goes quiet.** A dead agent sends nothing, so silence looks exactly
  like work. Past runs reported agents as "still going" for 8 and 18 hours
  after they had died, one of them 44 seconds after dispatch. Look, in this
  order:
  1. *The harness's active agent list.* In Claude Code, `ListAgents` shows
     every agent you spawned as `running`, `completed` or `killed` (in other
     harnesses, use the equivalent subagent/task list tool). `killed` or
     missing is dead. `completed` with no hand-back only says its turn ended,
     and an agent waiting on its own suite looks exactly like that, so step 2
     decides. Replacing one on the list status alone has paid for a
     duplicate review.
  2. *Its worktree and processes.* `git worktree list` maps the
     lane's branch to a path; then
     `find <path> -type f -mmin -30 -not -path '*/.git/*' | head -3` shows
     whether anything was written in the last half hour, and
     `lsof -a -d cwd -Fn | grep -c <path>` whether a process still runs there.
     Neither is true of a dead lane.
  3. *GitHub.* Does the branch have commits? A draft PR?

  A dead lane is replaced, not asked about. Stop the old task by name (that
  fails harmlessly when it is already gone), then dispatch a fresh agent of
  the same role as `<name>-b`, telling it what survived: the pushed branch to
  continue from, or nothing. The dead agent's worktree still holds the branch
  name, so the replacement checks the pushed branch out under a new local name
  (`git checkout -B <local> origin/<branch>`, pushing to `HEAD:<branch>`), as
  fixers do. Uncommitted work in the old worktree is lost to it; if step 2
  showed any, say where it is. Note the replacement in a comment on the issue.
  A lane that dies twice the same way is a finding: the machine may be out of
  something (see *Every agent fails at once*), or the job is too big for one
  agent. Park it rather than dispatching a third. If neither agent pushed
  anything, the issue is still unbuilt and can be split.
- **A node still reads blocked right after you closed its blocker.** GitHub's
  `issue_dependencies_summary` lags the live edge states — sometimes by long
  enough to stall a cycle. `frontier.py` cross-checks the summary against the
  edges themselves and warns when they disagree. Follow the resulting status.
  A stale count can hide an open blocker too, and a newly unblocked issue
  may already have an assignee, an open PR, or a human gate.
- **A completion notification you've seen before.** Notifications can re-fire —
  a reaped child process, a killed background watch — and each replay injects a
  full agent result into your context as if it were news. Before acting on any
  notification, check GitHub: if the PR, review comment, or merge it announces
  is already in the state you'd be advancing it to, the notification is a
  replay — drop it. GitHub dedupes your actions the same way it survives your
  compaction.
- **You get compacted mid-run, or the session restarts.** Re-read SKILL.md and
  `lane-cards.md` first: a summary keeps what happened and loses the rules,
  and past runs that skipped this started dispatching unnamed foreground
  agents with no worktree and writing fixes themselves. In Claude Code, the
  plugin's `SessionStart` hook prints a reminder when this happens (in
  harnesses without `SessionStart` hooks, treat any summarized history as the
  same trigger — and re-anchor on the Hard Invariants and `lane-cards.md` after
  every ~5 merges even without compaction). After a restart or resume, every
  agent and watch you started earlier is gone, whatever your summary says:
  check each in-flight lane as in *A lane goes quiet*. GitHub is your state,
  not your memory.
  Re-query the frontier: assignees mark claims, draft PRs mark work in progress,
  merged PRs mark done. The PR comments carry every review round, so you can
  recover which lanes had failed review and how many rounds they had spent.
  Rebuild the lane table from that and continue.
- **Stale claims from an earlier run.** Issues assigned to you with no branch and
  no PR are leftovers. Raise them in preflight, before the first dispatch, as
  one question covering all of them — not mid-run, one at a time.
- **The scope was wrong.** If the frontier reports blockers outside your scope,
  say so plainly — the run can't unblock them, so those subtrees will never
  become ready.
- **A PR body that isn't the one you think.** Before merging, confirm the body's
  only `Closes` line names the issue that lane was dispatched for. A clobbered or
  copy-pasted body closes someone else's node, and the frontier then reports work
  as done that nobody did — a lie you will believe next cycle.
- **An implementer that modified existing tests.** Sometimes legitimate: the
  issue changed the behaviour those tests encoded. Sometimes it is a regression
  being laundered into a green suite. You cannot tell from the report, so make
  the reviewer diff the test file against the base itself and account for every
  removed assertion. Expect this to clear as often as it convicts — checking it
  is cheap either way.
- **A new issue appears inside your scope mid-run.** A follow-up someone files
  against the parent shows up as `ready` on the next query. It was not in the
  contract you agreed, so don't dispatch it on the strength of the frontier
  alone: check its labels (a `needs-human`-style label settles it), then apply
  the contract's scope-growth rule — a split you filed is in scope; anything
  else is listed in the report, not dispatched. In one past run the graph grew
  from 33 nodes to 42 mid-run, and that run is the one that "never finished".
- **Every agent fails at once.** Before diagnosing any one of them, check the
  machine: `df -h` (disk full — prune worktrees, kill orphaned test servers),
  `gh api rate_limit` (exhausted — wait for the reset, and lengthen watch
  intervals), Actions billing (budget out — that's the human's). A
  shared-resource failure dressed as five agent failures sends five fixers after
  a problem none of them can see.

