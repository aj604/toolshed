# Lane cards: what you send each agent

Each role is a defined agent in this plugin, with its own instructions and tools.
None of the agents pin a model — omit `model` so every role inherits the
session's model. You don't paste a brief. You send a **lane card**: only the
facts that vary per dispatch. The agent already knows its job, its git
procedure, where its findings go, and what to return.

Dispatch every role with the Agent tool, `run_in_background: true`, and the
`subagent_type` below. Pass `model` only when the run contract overrides a role
or you are deliberately escalating a lane. Say so when you do (see *Choosing a
model for each lane* in SKILL.md).

| Role | `subagent_type` | `isolation` | `name` | Can edit? |
|---|---|---|---|---|
| Implementer | `workbench:implementer` | `worktree` | `impl-<n>` | yes |
| Spec reviewer | `workbench:spec-reviewer` | `worktree` | `review-<n>-r<k>` | mutations only (no Write) |
| Fixer | `workbench:fixer` | `worktree` | `fix-<n>-r<k>` | yes |
| Premise check | `workbench:premise-checker` | — | `premise-<n>` | no (read-only tools) |
| CI diagnostic | `workbench:ci-diagnostic` | — | `diag-<n>` | no (read-only tools) |
| Rebase | `workbench:rebaser` | `worktree` | `rebase-<n>` | yes |
| Verifier | `workbench:verifier` | `worktree` | `verify-<n>-r<k>` | mutations only (no Write) |

The read-only roles hold no Edit or Write tool, so "read-only" is enforced,
not just requested. Bash remains, because they need `gh` and `git`. The two
mutation roles can Edit, because mutation testing needs it, but they cannot
Write. Their detached checkout makes a push structurally impossible.

**Inline the issue body, verbatim, on every card that takes one.** An agent
told to "go read issue #42" re-fetches what you already hold, and starts
guessing if the issue is thin.

**Fill every field you know, and omit the ones that don't apply.** An empty
optional block is noise. A missing required field becomes an agent that
guesses.

## Dispatching outside Claude Code

When running in another harness (such as Antigravity, T3 Code, Gemini CLI, or
Codex), keep the same roles, lane cards, and boundaries, and map the dispatch
primitives as follows:

- **Role prompt fallback:** If the harness does not auto-load
  `plugins/workbench/agents/*.md` as named `subagent_type`s, read the
  corresponding `agents/<role>.md` file (stripping YAML frontmatter if needed)
  and prepend it verbatim above the lane card in the child prompt — never
  summarize or paraphrase it.
- **Worktree isolation & async execution:** Map `isolation: "worktree"` +
  `run_in_background: true` to the harness's isolated worktree + async
  delegation mechanism (for example, `delegate_task` with
  `isolation: "worktree"` and `mode: "async"`, or equivalent). Some hosts tell
  you to run the native `Agent` tool in the foreground and keep background work
  for their own delegate tool. Then every role goes through the delegate tool:
  a foreground batch holds you until its slowest agent returns, and an agent
  running in it can't end its turn to wait for a long suite.
- **A delegated task that comes back `completed`** is finished only if its text
  has the role's return lines. "Waiting on the suite" means its turn ended with
  the work undone, and nothing will wake it: message the same task to finish,
  or replace it.
- **Tool-restriction fallback:** When a harness does not enforce `tools:`
  frontmatter (`Read, Grep, Glob, Bash` or `Edit` without `Write`), the role
  prompt's read-only / no-commit / clean-restore rules still govern; confirm
  clean state and PR state rather than assuming tool-level blocking.
- **Background commands, liveness, and worktree cleanup:** Map `Bash`
  `run_in_background: true` to the harness's background command mode,
  `ListAgents` to the harness's active subagent/task list (falling back to
  worktree/process/GitHub checks), and pass `--worktree-dir` / `--prefix` to
  `prune_worktrees.py` when agent worktrees live outside
  `.claude/worktrees/agent-*`.

---

## Implementer

```
REPO:          <owner/repo of the code>
ISSUE TRACKER: <owner/repo of issues — omit if the same>
ISSUE:         #<n> — <title>
BRANCH:        <branch-name>
BASE:          <base-branch>   # the run's integration branch, or a blocker's branch when its work hasn't landed

--- ISSUE BODY ---
<full issue body, verbatim>
--- END ISSUE BODY ---

[--- CLARIFYING COMMENTS --- <comments that change the spec> --- END ---]
[--- WHERE THE ISSUE IS WRONG --- <premise-check corrections: claim, what is true, file + identifier> --- END ---]
[--- VERIFIED CONTEXT --- <the few facts earlier lanes established that this lane builds on, by identifier> --- END ---]
[FENCE:    <region that is yours> / <region belonging to #m, running beside you>]
[RESERVED: migration <NNNN> (<NNNN-1> is reserved for #m)]
[CONTINUE: PR #<pr>, already on BRANCH; built: <criteria>; still to build: <criteria>]   # a partial or dead lane's replacement
[BUILD:    CARGO_TARGET_DIR=<shared path> | delete target/ before exiting]
[SCRATCH:  <path outside worktree, e.g. /tmp/orchestrate-logs>]   # optional; agents default to /tmp/orchestrate-<issue>-<what>.log
```

Keep VERIFIED CONTEXT to the facts this lane actually builds on. A digest of
every earlier lane, growing with each merge, is how cards bloat. Name
identifiers, not line numbers, because line numbers are stale the moment
anything above them lands.

## Spec reviewer

```
REPO:   <owner/repo>
PR:     #<pr>
ISSUE:  #<n>
BRANCH: <branch>
ROUND:  <k>

--- ISSUE BODY ---
<full issue body, verbatim>
--- END ISSUE BODY ---

--- VERIFY ---
1. <a claim from the implementer's report: anything it said it verified, chose, or deemed safe>
2. <anything you are unsure of: suspected design deviation, scope creep, a fence it was asked to keep>
--- END ---
```

The implementer's report is free material for VERIFY. Wherever it says "I
verified", "this is safe because", or "I chose this reading", hand that over
as a claim to check. A reviewer told *the implementer claims X, go verify X*
comes back with something you can act on.

## Fixer

```
REPO:   <owner/repo>
ISSUE:  #<n>
PR:     #<pr>
BRANCH: <branch>
ROUND:  <k>   # the review round whose findings it fixes
[CATCH UP: <base-branch>]   # the base moved under this lane: merge it in before fixing
[SCRATCH:  <path outside worktree, e.g. /tmp/orchestrate-logs>]   # optional; defaults to /tmp/orchestrate-<issue>-<what>.log

--- ISSUE BODY ---
<full issue body, verbatim>
--- END ISSUE BODY ---
```

The fixer reads the findings off the PR itself. Never paste them.

Model: inherit the session model by default. If the run contract uses a cheaper
tier for mechanical work, a round-1 `defect` is the only fixer case safe to step
down; `design` and any lane past round 1 stay at full strength.

## Premise check

```
REPO:  <owner/repo> — local path <path>
ISSUE: #<n> — <title>
[BASE:     <base-branch>]   # optional; check origin/<BASE> when local HEAD lags the integration branch

--- ISSUE BODY ---
<full issue body, verbatim>
--- END ISSUE BODY ---

--- CLAIMS ---
1. <a file that supposedly exists / function to extend / mechanism to reuse / behaviour described as current>
...
--- END ---
```

Extract the claims yourself. A check that has to sweep the repo to find its
own subject has stopped being well defined.

## CI diagnostic

```
REPO:  <owner/repo>
PR:    #<pr> (branch <branch>)
CHECK: <failing job name>
RUNS:  <run ids — at least two strikes on fresh merge commits>
```

## Rebase

```
REPO:   <owner/repo>
PR:     #<pr>
BRANCH: <branch>
BASE:   <base-branch>
[RENUMBER: migrations/0021_x.sql -> 0022 (0021 was taken by #m)]
[SCRATCH:  <path outside worktree, e.g. /tmp/orchestrate-logs>]   # optional; defaults to /tmp/orchestrate-<issue>-<what>.log
```

## Verifier

```
REPO:         <owner/repo>
PR:           #<pr>
BRANCH:       <branch>
ROUND:        <k>   # the review round whose test gaps the fixer closed
REVIEWED_SHA: <the head commit that round reviewed>
```

Before you dispatch it, confirm the fix touched only test files. Check the
whole range since the review, not just the latest commit, because a fixer may
push more than once:

```bash
gh api repos/OWNER/REPO/compare/<reviewed-sha>...<head-sha> --jq '[.files[].filename]'
```

---

## Reading what comes back

Every role returns a few lines, never a report, and puts its account on the PR:

| Role | Returns | You act on |
|---|---|---|
| Implementer | PR, BRANCH, SIZE, SUMMARY, CRITERIA, TESTS, MUTATIONS, JUDGEMENT, NOTED | criteria left unbuilt (continue the same branch), any JUDGEMENT, and claims to put in the reviewer's VERIFY |
| Spec reviewer / verifier | VERDICT, KIND, POSTED | KIND distinguishes a located `defect` from a `design` rethink (and gates any contract tier override); PASS goes on to landing; a verifier's CHANGES_REQUIRED goes to a full re-review |
| Fixer | PUSHED, CLOSED, FILES, TESTS, POSTED | FILES `tests-only` lets you use a verifier instead of a full re-review (confirm with the compare call) |
| Rebase | PUSHED, RESOLUTION, TESTS | `semantic` needs a re-review; `none` or `mechanical` doesn't |
| Premise check | claim verdicts, SIZE line, suggested split | MATERIAL WRONG becomes a correction on the card; a suggested split is yours to take or leave |
| CI diagnostic | VERDICT, CAUSE, EVIDENCE, FIX | See *Flaky and broken gates* in SKILL.md |

## Why these roles and not others

**The implementer/reviewer split** exists because the context that wrote the
code is the worst judge of whether it matches the spec. It knows what it
*meant*, so it reads that intent into the diff.

**The fixer is separate** for the same reason, plus one more. Reusing the
implementer would resume its entire context for round two, which pushes a lane
into the hundreds of thousands of tokens and then kills it with nothing to
show. Findings that live on the PR are what make the split cheap: nothing has
to be carried between agents.

**More reviewers** (security, performance, style) are possible, but each costs
a full agent per node. If the repo has a review agent the user already trusts,
dispatch it alongside the spec review rather than widening the spec
reviewer's question.
