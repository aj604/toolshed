import argparse

from seating.picker import best_available
from seating.plan import read_plan


def pick(args):
    found = best_available(read_plan(args.plan), args.party)
    if found is None:
        print(f"no {args.party} seats together")
        return 1
    print(f"{found[0].row}: {' '.join(str(s.number) for s in found)}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="seating")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("pick", help="pick the best free seats for a party")
    p.add_argument("--plan", required=True, help="CSV file with the seats")
    p.add_argument("--party", required=True, type=int, help="how many people")
    p.set_defaults(run=pick)
    args = parser.parse_args(argv)
    return args.run(args)
