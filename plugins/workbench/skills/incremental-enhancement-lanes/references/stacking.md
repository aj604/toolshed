# Stacking recipes

Everything here assumes the branch convention the loop depends on:

```
lane/<slug>/r<n>          base = lane/<slug>/r<n-1>,  or the recorded stack base when n = 1
```

The convention isn't cosmetic — `scripts/lanes.py` reconstructs the entire run
from it after a compaction, so a branch named off-pattern is a branch that
vanishes from your state.

## Opening a round's PR onto its parent

The implementer does this, but you need to recognize a correct one:

```bash
gh pr create --repo OWNER/REPO \
  --base lane/cli-ergonomics/r1 \
  --head lane/cli-ergonomics/r2 \
  --draft --title "..." --body "..."
```

The tell for a broken stack is a round-2 diff that contains round 1's changes.
If round 1 is still open and round 2 targets the stack base, fix it in place:

```bash
gh pr edit <pr> --repo OWNER/REPO --base lane/cli-ergonomics/r1
```

Retargeting is safe and cheap — GitHub recomputes the diff. Do it before a
reviewer reads it, not after; a reviewer handed three rounds of work will report
findings against code that already passed review.

## Reading a stack

```bash
gh pr list --repo OWNER/REPO --state open \
  --json number,headRefName,baseRefName,isDraft,title \
  --jq 'sort_by(.headRefName)[] | "\(.number)  \(.headRefName)  <- base \(.baseRefName)"'
```

Or let the script group it by lane and flag the breaks:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/incremental-enhancement-lanes/scripts/lanes.py" --repo OWNER/REPO
python3 "${CLAUDE_PLUGIN_ROOT}/skills/incremental-enhancement-lanes/scripts/lanes.py" --repo OWNER/REPO --json    # to branch on it
```

For a named foundation, append `--lane cli-ergonomics --base release/next`
to either helper command, substituting the charter's lane and branch.
JSON reports the expected foundation as `stack_base` and the repository
default separately as `default_branch`.

## When the stack base moves

A new commit on the stack base alone requires no action. If conflicts or repository
rules require a rebase, pause that lane and send the entire restack to one
implementer in a clean, isolated worktree. Record every original remote tip
before rewriting any of them. Each child needs its **old** parent as the cutoff
and its **new** parent as the destination.

For a two-round lane, after substituting the slug and repo:

```bash
set -e
git fetch origin
: "${STACK_BASE:?Set STACK_BASE to the branch recorded in the charter}"
r1=lane/cli-ergonomics/r1
r2=lane/cli-ergonomics/r2
old1=$(git rev-parse "origin/$r1")
old2=$(git rev-parse "origin/$r2")
git merge-base --is-ancestor "$old1" "$old2"
git switch --detach "$old1"
git rebase "origin/$STACK_BASE"
new1=$(git rev-parse HEAD)
git switch --detach "$old2"
git rebase --onto "$new1" "$old1"
new2=$(git rev-parse HEAD)
git push --atomic --force-with-lease="refs/heads/$r1:$old1" --force-with-lease="refs/heads/$r2:$old2" origin "$new1:refs/heads/$r1" "$new2:refs/heads/$r2"
```

For deeper stacks, repeat the ancestry check and child rebase for each link and
include every rewritten tip and lease in the push. Stop on divergence, conflicts
or a refused push and inspect the lane before retrying. Recheck diffs and CI on
the updated heads. Routine maintenance costs no fix round.

## When the user merges a mid-stack PR during the run

Check the immediate child against the merged PR’s base. GitHub may retarget
the child when the merged branch is deleted. If it still points to the old
branch, retarget the child with `gh pr edit <child-pr> --repo OWNER/REPO --base <new-base>`.

```bash
gh pr view <child-pr> --repo OWNER/REPO --json baseRefName,mergeable,mergeStateStatus
gh pr diff <child-pr> --repo OWNER/REPO
```

Even a mergeable child can repeat its parent's changes after a squash or rebase
merge. If it does, send the implementer the original parent SHA as the cutoff
and the updated base as the destination for the child rebase above. Restack
all descendants in order.

## Verifying a round is really only one round

Before you accept a `PASS`, the cheapest check that the stack is sound:

```bash
gh pr diff <pr> --repo OWNER/REPO --name-only
```

Two things to look at: the file list should sit inside the lane's `OWNS` globs,
and it should not repeat the file list of the round below it wholesale. Same
files across consecutive rounds is normal for a lane deepening one area; if the
paths overlap, inspect the actual diff for repeated changes before concluding
the base is wrong.

## Handing the stacks over

The run ends with everything open. What the user needs is the review order, since
the top of a stack can't be read without the bottom:

```bash
gh pr list --repo OWNER/REPO --state open --json number,headRefName,title \
  --jq 'sort_by(.headRefName)[] | "#\(.number) \(.headRefName) — \(.title)"'
```

Present it grouped by lane, bottom-first, with each lane's charter one-liner
above it. If the user wants to take a whole lane, merging bottom-up with branch
deletion at each step lets GitHub retarget the rest as it goes:

```bash
gh pr merge <r1-pr> --repo OWNER/REPO --squash --delete-branch
# r2's PR now targets the stack base; check it, then repeat
```

Say that as a suggestion, and stop. Merging is the human's decision in this
skill — including the merge order.

## Where native tooling helps

If the repo already uses a stacking tool (Graphite, `git town`, `spr`, `ghstack`),
its restack command replaces the manual rebase chain above and will be more
reliable than it. Check for its config before hand-rolling:

```bash
ls .graphite_repo_config .git-town.toml 2>/dev/null
```

Don't introduce one that isn't already there — a stacking tool changes how
everyone on the repo works, which is far outside what this run was authorized to
decide.
