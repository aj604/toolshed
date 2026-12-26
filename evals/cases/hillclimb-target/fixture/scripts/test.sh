#!/bin/sh
# The whole suite, as CI runs it.
cd "$(dirname "$0")/.." && exec python3 -m unittest discover -s tests -v
