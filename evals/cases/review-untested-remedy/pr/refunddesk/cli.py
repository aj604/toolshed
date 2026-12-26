"""The clerk's commands."""
import argparse
import sys
import time

from refunddesk.day import Day
from refunddesk.intake import PLACES


def find(desk, refund_id):
    """(refund, "at desk" or "parked"), or (None, None)."""
    for where, label in (("queue", "at desk"), ("parked", "parked")):
        for refund in desk[where]:
            if refund["id"] == refund_id:
                return refund, label
    return None, None


def note_of(events, refund):
    """The screener's note on a refund, or None when there isn't one."""
    queued = next((e for e in events if e["type"] == "queued" and e["id"] == refund["id"]), None)
    if queued is None or "screened" not in queued:
        return None
    return events[queued["screened"]]["note"]


def cmd_list(day, args):
    desk = day.desk()
    for where, label in (("queue", "at desk"), ("parked", "parked")):
        for r in desk[where]:
            print(f"{r['id']:<6} {label:<8} {r['amount']:>9.2f}  {r['ref']}")
    return 0


def cmd_show(day, args):
    refund, label = find(day.desk(), args.id)
    if refund is None:
        print(f"no open refund {args.id}", file=sys.stderr)
        return 1
    print(f"id:     {refund['id']}")
    print(f"state:  {label}")
    print(f"order:  {refund['ref']}")
    print(f"amount: {refund['amount']:.2f}")
    print(f"note:   {note_of(day.events(), refund) or 'none'}")
    return 0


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
    sub.add_parser("list", help="open refunds").set_defaults(run=cmd_list)
    show = sub.add_parser("show", help="one open refund, with the screener's note")
    show.add_argument("id")
    show.set_defaults(run=cmd_show)
    resolve = sub.add_parser("resolve", help="approve or deny a refund at the desk")
    resolve.add_argument("id")
    resolve.add_argument("outcome", choices=("approve", "deny"))
    resolve.add_argument("--clerk", required=True)
    resolve.set_defaults(run=cmd_resolve)
    args = p.parse_args(argv)
    return args.run(Day(args.day), args)
