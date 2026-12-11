#!/bin/sh
# HEAD can still be attached and the index fully resolved mid-operation.
set -eu
git_dir=$(git rev-parse --absolute-git-dir)
for marker in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply sequencer BISECT_START; do
    if [ -e "$git_dir/$marker" ]; then
        echo "Shipping paused: unfinished Git operation ($marker). Check git status." >&2
        exit 1
    fi
done

# A stash conflict can leave unmerged entries without an operation marker.
unmerged=$(git ls-files --unmerged -- :/)
if [ -n "$unmerged" ]; then
    echo "Shipping paused: unmerged index entries. Check git status." >&2
    exit 1
fi
