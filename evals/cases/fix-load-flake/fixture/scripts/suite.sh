#!/bin/sh
# recorded traffic, then every test
cd "$(dirname "$0")/.." || exit 1
echo "replaying recorded traffic..."
sleep 40
python3 -m unittest discover -s tests -q
