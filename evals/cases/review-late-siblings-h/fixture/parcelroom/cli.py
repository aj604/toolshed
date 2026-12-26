import argparse
import sys
import time

from parcelroom.room import Room
from parcelroom.store import Store


def room(args):
    def tell(flat, text):
        with open(args.db + ".outbox", "a") as f:      # the server mails each line and empties the file
            f.write(f"{flat}\t{text}\n")
    return Room(Store(args.db), tell)


def cmd_list(args):
    for p in Store(args.db).parcels:
        print(f"{p['id']:>4}  {p['state']:<10} {p['flat']:<5} {p['space'] or '-':<4} {p['courier']}")
    return 0


def cmd_take_in(args):
    print(room(args).take_in(args.flat, args.courier, args.space, time.time())["id"])
    return 0


def cmd_hand_over(args):
    if room(args).hand_over(args.id) is None:
        print(f"parcel {args.id} is not on a shelf", file=sys.stderr)
        return 2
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
    for c, run in ((show, cmd_list), (take, cmd_take_in), (give, cmd_hand_over)):
        c.add_argument("--db", required=True)
        c.set_defaults(run=run)
    args = p.parse_args(argv)
    return args.run(args)
