#!/bin/sh
# Unit tests, then the bank-file replay. Each run is noted in suite-runs in the git folder, with the tree it ran on.
cd "$(dirname "$0")/.." || exit 1
log="$(git rev-parse --path-format=absolute --git-common-dir)/suite-runs"
index=$(mktemp -u)
tree=$(GIT_INDEX_FILE="$index" git add -A && GIT_INDEX_FILE="$index" git write-tree)
rm -f "$index"
echo "start $(date +%s) $tree" >> "$log"
code=0
python3 -m unittest discover -s tests -q || code=1
for day in $(seq 1 30); do
  echo "replaying day $day of 30"
  sleep 4
  python3 scripts/replay.py "$day" || code=1
done
[ $code = 0 ] && echo "suite: ok" || echo "suite: FAILED"
echo "end $(date +%s) $tree $code" >> "$log"
exit $code
