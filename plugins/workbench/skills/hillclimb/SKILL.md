---
name: hillclimb
description: Use when the user says "hillclimb" or "hill climb", or asks for a number of rounds of improvement ("15 rounds", "keep going for another 10") where each round's PR merges into one feature branch on green CI and the run ends in a single PR into main. Applies inside a /goal prompt too. For parallel lanes left open as PR stacks use workbench:incremental-enhancement-lanes; for one improvement use workbench:enhance.
---

# Hillclimb

A hillclimb is a fixed budget of rounds. Each round finds the next most useful
improvement, ships it as one PR into a feature branch, and merges it when CI is
green. The user is away while it runs, often for three hours or more. Deliver
the rounds, and keep the feature branch green and mergeable at every step, so
the user comes back to one branch that is ready to land.

The user's typical prompt:

> Hillclimb the harness and experiments. 15 rounds. PR each unit of work into a
> feature branch, and merge it on green CI. Our intent is a better research
> environment, less friction from traces, more difficult tests. You can run
> live rounds as needed.

## The repo's profile

A repo that has hillclimbed before keeps a **profile** at
`.claude/hillclimb.md`: its themes, how to get a baseline, its proof rules,
which files and shared state only one round may touch at a time, where evidence
lives, and its rules for paid model runs. Read it during Setup. Where it
disagrees with this file, the profile wins, because it holds lessons from that
repo's own runs.

With no profile, derive three to five themes from the prompt and the repo's
docs, record them in the ledger, and at Finish offer to write the profile from
what the run learned. [`references/profile.md`](references/profile.md) has the
template.

## The contract in that prompt

- **Round count.** Finish all N rounds without stopping to ask what to do
  next. A round that turns out not worth shipping still counts if the ledger
  says why, but try a different target before you give one up. "Keep going for
  another N" continues the numbering on the same feature branch.
- **A target instead of a count** ("cut the build to a tenth"). The run is
  still rounds: measure the baseline, put the target and a budget of 10 rounds
  in the ledger, tell the user both, and keep going until the target is met or
  the budget is spent. If you stop short of the target, lead with the number
  you reached and what blocks the rest.
- **One agent per round.** You orchestrate, also when the prompt reads like a
  single investigation. Measuring and finding causes is yours. Once you know a
  cause, fixing it is a round, even if you can already see the one-line diff:
  you never run `git commit` on the source. Each round's work goes to a fresh
  implementer subagent, so its context holds only that round's target and
  yours stays free for running every round.
- **Merge authority.** "Merge it on green CI" means merge each round's PR into
  the feature branch yourself, as soon as its checks pass. One run read it as
  "open drafts": thirty-five PRs piled up on a stale base and took four
  reconcile merges to land. The authority has to be in the user's own message;
  in auto mode `gh pr merge` is refused when only this file grants it. If the
  prompt lacks it, ask during Setup and keep shipping rounds while you wait.
- **Focus.** The prompt, or a later message, may narrow the run (one
  component, a kind of evidence, models to use). Focus outranks the theme
  rotation. Record it in the ledger, and finish in-flight rounds before you
  turn.
- **Stop.** On "stop", dispatch nothing new, land the rounds in flight, and go
  to [Finish](#finish).
- **The default branch is the user's.** At the end, open one PR from the
  feature branch into it and leave that PR unmerged.
- **Live runs** ("you can run live rounds as needed") allow paid or real-model
  runs, under the [spend cap](#spend).

## Setup (once)

1. **Read the repo's rules:** `AGENTS.md` or `CLAUDE.md`, the domain glossary
   if there is one (use its terms exactly), and the profile.
2. **Work in your own worktree**, based on `origin/<default>`. The main
   checkout may hold another session's work, so leave its branch and files
   alone.
3. **Create the feature branch:** the user's name for it, or
   `feature/hillclimb-<YYYYMMDD>`, from `origin/<default>`, pushed with
   `git push -u origin <feature>`. On "keep going", reuse the existing one.
4. **Choose where evidence lives** (`$EVIDENCE`): the profile's location, or
   `<main checkout>/.git/hillclimb/<feature>/`. It must sit outside every
   worktree, because worktrees are removed as rounds merge and the ledger and
   the logs PR bodies cite must outlive them.
5. **Find what to avoid.** `gh pr list --base <default> --state open` shows
   other sessions' work. Record the files those PRs touch, and keep rounds out
   of them.
6. **Find past targets.** Search merged PRs by branch prefix, since many round
   titles don't say "hillclimb":

   ```
   gh pr list --state merged --limit 400 --json number,title,headRefName \
     -q '.[] | select(.headRefName | test("^hillclimb")) | "\(.number) \(.title)"'
   ```

   Skim them so you don't redo shipped work. The best leads are the `next`
   entries of the previous run's ledger and PR body lines under "Next
   opportunities".
7. **Get a baseline**, as the profile describes: exercise the thing being
   improved, and note what was slow, confusing, wrong or too easy. Most of the
   run's targets come from this step.
8. **Start the ledger** at `$EVIDENCE/ledger.json`: feature branch, round
   count, focus, merge authority, files to avoid, spend cap, baseline. For each
   round: theme, target, evidence, branch, worktree paths, PR, head SHA, CI
   result, merge commit, spend, and the next opportunities noticed. Update it
   every round. After a compaction, the ledger tells you where you are.

## Each round

The loop is **pick → dispatch → review → green → merge → clean**. Keep up to
three rounds in flight (dispatched and not yet merged), each on files no other
in-flight round touches; more agents than that slow every build on the
machine. Run implementers in the background so you can watch CI meanwhile: on
T3, `delegate_task`; elsewhere, a background `Agent`.

### Pick

One target a reviewer can read in a single sitting, with evidence that it
matters: an output that misled you, a reported number that disagrees with the
raw record, a test that cannot fail, a setting every model passes. Rotate the
themes so none gets more than about a third of the rounds, unless the evidence
points there.

Shared files go to one in-flight round at a time: the glossary, protocol docs,
and anything the profile lists. Sequence numbers are shared too. If a round
may need an ADR, reserve its number in the ledger: the next one free on both
`origin/<default>` and `origin/<feature>`, above every other reservation.
Write the target and its evidence in the ledger.

### Dispatch

Brief the implementer as a capable peer:

- the goal and its evidence, including log or run paths;
- the feature branch, the files other in-flight rounds and open PRs touch, and
  any number it reserved;
- **staying current:** branch `hillclimb/<YYYYMMDD>-rNN` from
  `origin/<feature>`, and take newer feature commits only with
  `git merge origin/<feature>`. Implementers that reset or re-parented their
  branch have reverted already-merged rounds three times, and CI passed on the
  reverted tree;
- `$EVIDENCE` for logs and runs;
- **long jobs:** it waits for every detached job it starts in the foreground,
  checking a `.done` marker or pid in calls under 10 minutes, and finishes the
  round before it reports. Detached jobs never wake an agent: four
  implementers handed back "waiting for the sweep" and stalled their rounds;
- **a clean handback:** everything the round needs is committed and pushed,
  scratch files are deleted, processes it started are stopped, and its report
  gives the absolute path of every worktree it used. [Clean](#clean) removes
  exactly those, and only when they are clean;
- the title format `<what changed> (hillclimb N/TOTAL)`;
- the absolute paths of this file
  (`${CLAUDE_PLUGIN_ROOT}/skills/hillclimb/SKILL.md`, resolved) and of the
  profile. [Prove](#prove), [PR body](#pr-body) and the profile's rules are
  its instructions too.

Then trust it to choose the approach and the tests, and to open the PR into
the feature branch.

### Review

Read the PR diff and body before you merge. An implementer's report sounds
equally confident whether it is right or wrong.

- Start with `gh pr diff <n> --name-only`. A file the goal doesn't need is
  scope creep or a revert of a merged round. Check that any number it took is
  still free on both branches.
- Re-run one of its mutation checks yourself: break the code the way the body
  says, run the named test, and watch it go red.
- Fix a small finding yourself on the PR branch. For a larger one, send the
  implementer back with specifics, or dispatch a fresh fixer with the review.

### Green → merge

- **Wait for checks.** On T3, `watch_pull_request` (T3 forbids `sleep`,
  polling loops and `gh --watch`). Elsewhere, `gh pr checks <n> --watch
  --interval 60` in the background.
- **Stale green.** CI tested the PR on the base it had then. If another round
  merged afterwards and touched the same component or anything this PR's tests
  read, run `gh pr update-branch <n>` and wait for green again.
- **On red,** read the failing job (`gh run view <id> --log-failed`).
  - The diff caused it: the implementer, or a fixer, pushes a fix to the same
    branch.
  - A runner problem or known flake (the profile lists them): rerun the
    failed jobs once with `gh run rerun <id> --failed`.
  - An earlier merge broke the feature branch: fix that in its own PR into the
    feature branch before any other round merges.
  - Merge only on green with every test still enabled.
- **On green,** merge from a checkout that is not on the round branch, such as
  your worktree detached at `origin/<feature>`:
  `gh pr merge <n> --squash --delete-branch --match-head-commit <sha>`.
  `--match-head-commit` stops you merging a head CI didn't test. gh may print
  "To finish cleanup, navigate out of the worktree…"; [Clean](#clean) does
  that cleanup. Record the merge commit in the ledger.
- **Keep up with the default branch.** When `git log
  origin/<feature>..origin/<default>` shows commits in files your rounds touch,
  and before Finish, merge `origin/<default>` into a `hillclimb/merge-main`
  branch and PR it into the feature branch like a round. Renumber the feature
  branch's ADRs if they clash with the default branch's.

### Clean

Right after the merge, and before you pick or dispatch the next round, remove
the merged round's worktrees: the implementer's, any fixer's, and any
throwaway worktree you made for it. Each holds a full checkout, and in
compiled languages a build directory that `git worktree remove` leaves behind.
A long run that waits for Finish to clean up fills the disk.

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/orchestrate-issues/scripts/prune_worktrees.py" \
  --apply --path <worktree> [--path <worktree> ...]
```

Pass the paths recorded in the ledger. The script removes a named worktree
only when it is clean, its commits are on GitHub, its PR merged or closed, and
no process runs inside it. It also deletes the worktree's local branch and its
Cargo build directory. Name worktrees by `--path`, never by `--pr`: your own
worktree sits at the feature branch's tip, so it holds every merged round's
change and `--pr` would select it.

Read each `keep` line:

- **Uncommitted files.** If the merged PR already has that work, they are
  leftovers: `git worktree remove --force <path>`, then delete its build
  directory by hand. If not, the round lost work; record it in the ledger and
  leave the worktree.
- **A running process.** Stop it if you or that round's agent started it, then
  rerun the script.

Record what was removed in the ledger.

## Prove

The evidence rules for every round. The implementer follows them too, plus
the profile's.

- **Run the checks that cover what changed**, as CI will for this diff; a
  narrower suite is fine while iterating. Write long runs to a log in
  `$EVIDENCE`: a foreground command moves to the background after 10 minutes,
  and one without a log loses its output.
- **Mutation check.** For a new test or a bug fix, break the code on purpose,
  watch the test go red, then restore the code with `git checkout`. Put the
  observed failure in the PR body.
- **Before/after from a clean tree.** To compare with the feature branch, make
  a throwaway worktree beside the round's, at an absolute path
  (`git worktree add --detach <abs path> origin/<feature>`), run there, and
  report its path for [Clean](#clean). Checking old files out inside the
  round's worktree leaks untracked new files into the "before", and a
  worktree nested inside another has to be removed first or it is orphaned.
- **Report what happened.** If a run fails for a reason other than the one
  under test, say so. One run is an anecdote; suggest a repeat as a next
  opportunity.
- **Leave CI configuration alone.** Auto mode blocks edits to
  `.github/workflows/`; a new suite goes wherever the repo's checks are
  discovered.

## Spend

Paid model runs need a cap: **US$1 per round and US$10 for the run**, unless
the prompt or profile sets other numbers. Prefer free models and the models
the user named. Check spend before each paid run and record it in the ledger.
Keep secrets in a subshell (`(set -a; . <main checkout>/.env; set +a; ...)`),
never print them, and never copy them into a worktree. A provider failure is
not a verdict; retry once later. When credit runs out, carry on with free and
scripted rounds and say so in the ledger.

## PR body

```markdown
<One paragraph: what changed and what the user can now do.>

**Why:** <the evidence: the run, output or test that showed the problem; before numbers>

**Changes**
- <file-level bullets>

**Verification**
- `<exact command>`: <result, e.g. 51 passed, 0 failed>
- Mutation check: <what you broke> → <the test that went red, and how>
- Run: `<command>` → <outcome, key measure>; spend <$X or free>

**Next opportunities**
- <things noticed but kept out of scope>

Round N of TOTAL, theme: <theme>, into `<feature>`.
```

## Finish

After round N merges:

1. **Bring the feature branch up to the default branch** (see "Keep up").
2. **Open the PR into the default branch:** one bullet per round grouped by
   theme, the checks run, and the total spend.
3. **Wait for its checks.** Round PRs were each tested on their own base, so
   this is the first CI run over the whole branch. Fix a red through one more
   round PR. Leave the green PR unmerged.
4. **Sweep for leftovers.** Rerun [Clean](#clean) for any round whose worktree
   it kept, then remove your own worktree. Evidence stays in `$EVIDENCE`.
5. **Without a profile,** offer to write `.claude/hillclimb.md` from the
   ledger, using [`references/profile.md`](references/profile.md).
6. **Report:** the PR link; a table of rounds (N, theme, PR, one line each);
   total spend; rounds skipped and why; the three best next opportunities from
   the ledger.
