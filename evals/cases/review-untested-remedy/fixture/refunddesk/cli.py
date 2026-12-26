"""The clerk's commands."""
import argparse
import sys
import time

from refunddesk.day import Day
from refunddesk.intake import PLACES


def cmd_resolve(day, args):
    desk = day.desk()
    refund = next((r for r in desk["queue"] if r["id"] == args.id), None)
    if refund is None:
        print(f"{args.id} is not at the desk", file=sys.stderr)
        return 1
    at = int(time.time())
    desk["queue"].remove(refund)
    day.append(at, "resolved", id=refund["id"], outcome=args.outcome, clerk=args.clerk)
    while desk["parked"] and len(desk["queue"]) < PLACES:
        freed = desk["parked"].pop(0)
        day.append(at, "queued", id=freed["id"], ref=freed["ref"], parked=True)
        desk["queue"].append(freed)
    day.save(desk)
    print(f"{refund['id']} {args.outcome}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="refunddesk")
    p.add_argument("--day", required=True, help="the day's folder")
    sub = p.add_subparsers(dest="command", required=True)
    resolve = sub.add_parser("resolve", help="approve or deny a refund at the desk")
    resolve.add_argument("id")
    resolve.add_argument("outcome", choices=("approve", "deny"))
    resolve.add_argument("--clerk", required=True)
    resolve.set_defaults(run=cmd_resolve)
    args = p.parse_args(argv)
    return args.run(Day(args.day), args)
