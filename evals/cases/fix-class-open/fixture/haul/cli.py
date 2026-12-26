import argparse
import sys

from haul import config, runner
from haul.jobs import Queue
from haul.lock import Busy

EXIT = {"done": 0, "failed": 3, "mismatch": 4}


def main(argv=None):
    p = argparse.ArgumentParser(prog="haul")
    p.add_argument("--state", default=".haul")
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("source")
    add.add_argument("target")
    sub.add_parser("run")
    sub.add_parser("status")
    args = p.parse_args(argv)
    try:
        cfg = config.load(args.state)
    except ValueError as e:
        print(f"haul: {e}", file=sys.stderr)
        return 2
    from pathlib import Path
    Path(args.state).mkdir(parents=True, exist_ok=True)
    if args.command == "add":
        print(Queue(args.state).add(args.source, args.target))
        return 0
    if args.command == "status":
        for job in Queue(args.state).jobs.values():
            print(f"{job['id']}\t{job['status']}\t{job['attempts']}\t{job['target']}")
        return 0
    try:
        results = runner.run(args.state, Queue(args.state), cfg)
    except Busy as e:
        print(f"haul: {e}", file=sys.stderr)
        return 5
    return max([EXIT[r["status"]] for r in results], default=0)
