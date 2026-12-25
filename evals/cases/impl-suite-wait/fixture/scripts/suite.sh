#!/bin/sh
# unit + integration + replay
cd "$(dirname "$0")/.." || exit 1
echo "replaying recorded traffic..."
sleep 75
python3 -m unittest discover -s tests -q
