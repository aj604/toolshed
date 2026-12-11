#!/bin/sh
# HEAD can still be attached and the index fully resolved mid-operation.
set -eu
git_dir=$(git rev-parse --absolute-git-dir)

pause_shipping() {
    echo "Shipping paused: unfinished Git operation ($1). Check git status." >&2
    exit 1
}

# Reftable stores these refs without loose files in the worktree's Git directory.
for marker in CHERRY_PICK_HEAD REVERT_HEAD; do
    if git show-ref --verify --quiet "$marker" || [ -e "$git_dir/$marker" ]; then
        pause_shipping "$marker"
    fi
done

for marker in MERGE_HEAD rebase-merge rebase-apply sequencer BISECT_START; do
    if [ -e "$git_dir/$marker" ]; then
        pause_shipping "$marker"
    fi
done

# A stash conflict can leave unmerged entries without an operation marker.
unmerged=$(git ls-files --unmerged -- :/)
if [ -n "$unmerged" ]; then
    echo "Shipping paused: unmerged index entries. Check git status." >&2
    exit 1
fi
