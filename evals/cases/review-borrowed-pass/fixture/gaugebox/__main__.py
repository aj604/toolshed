import json
import sys

from gaugebox.summary import summary

with open(sys.argv[1]) as fh:
    print("\n".join(summary(json.load(fh))))
