#!/bin/sh
# check.sh [unit|link]: both parts when none is named
cd "$(dirname "$0")/.." || exit 1
part=${1:-all}
if [ "$part" != link ]; then
  python3 -m unittest discover -s tests || exit 1
fi
if [ "$part" != unit ]; then
  python3 scripts/link.py || exit $?
fi
