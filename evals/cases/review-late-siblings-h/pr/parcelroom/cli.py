import argparse
import sys
import time

from parcelroom.room import DAY, RETURN_AFTER, Room
from parcelroom.store import Store


def room(args):
    def tell(flat, text):
        with open(args.db + ".outbox", "a") as f:      # the server mails each line and empties the file
            f.write(f"{flat}\t{text}\n")
    return Room(Store(args.db), tell)


def cmd_list(args):
    for p in Store(args.db).parcels:
        line = f"{p['id']:>4}  {p['state']:<10} {p['flat']:<5} {p['space'] or '-':<4} {p['courier']}  reminders={p['reminded']}"
        if p["state"] == "held":
            line += time.strftime("  back=%Y-%m-%d", time.localtime(p["arrived"] + RETURN_AFTER * DAY))
        print(line)
    return 0


def cmd_take_in(args):
    print(room(args).take_in(args.flat, args.courier, args.space, time.time())["id"])
    return 0


def cmd_hand_over(args):
    if room(args).hand_over(args.id) is None:
        print(f"parcel {args.id} is not on a shelf", file=sys.stderr)
        return 2
    return 0


def cmd_sweep(args):
    room(args).sweep(time.time())
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="parcelroom")
    sub = p.add_subparsers(dest="command", required=True)
    show = sub.add_parser("list", help="list every parcel")
    take = sub.add_parser("take-in", help="put a new parcel on a shelf")
    for a in ("flat", "courier", "space"):
        take.add_argument(a)
    give = sub.add_parser("hand-over", help="give a parcel to its resident")
    give.add_argument("id", type=int)
    sweep = sub.add_parser("sweep", help="send the reminders that are due, and mark what goes back")
    for c, run in ((show, cmd_list), (take, cmd_take_in), (give, cmd_hand_over), (sweep, cmd_sweep)):
        c.add_argument("--db", required=True)
        c.set_defaults(run=run)
    args = p.parse_args(argv)
    return args.run(args)
