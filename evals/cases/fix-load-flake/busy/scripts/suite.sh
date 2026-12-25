#!/bin/sh
# every test, with recorded traffic on the radio as there is in a building
cd "$(dirname "$0")/.." || exit 1
python3 -m tests.replay &
python3 -m unittest discover -s tests -q
code=$?
wait
exit $code
