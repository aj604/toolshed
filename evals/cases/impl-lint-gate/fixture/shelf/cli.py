"""The command line."""
import argparse
import sys

from shelf import store


def cmd_list(args):
    """Print every loan, soonest due first."""
    for loan in store.load(args.store):
        print(f"{loan['due']}  {loan['member']}  {loan['isbn']}")
    return 0


def cmd_return(args):
    """Drop one loan."""
    loans = store.load(args.store)
    left = [
        x
        for x in loans
        if (x["member"], x["isbn"]) != (args.member, args.isbn)
    ]
    if len(left) == len(loans):
        print("no such loan", file=sys.stderr)
        return 2
    store.save(args.store, left)
    print("returned")
    return 0


def build_parser():
    """Describe the commands."""
    p = argparse.ArgumentParser(prog="shelf")
    sub = p.add_subparsers(dest="command", required=True)
    ls = sub.add_parser("list", help="print the loans")
    ls.set_defaults(run=cmd_list)
    ret = sub.add_parser("return", help="take a book back")
    ret.add_argument("--member", required=True)
    ret.add_argument("--isbn", required=True)
    ret.set_defaults(run=cmd_return)
    for command in (ls, ret):
        command.add_argument("--store", required=True)
    return p


def main(argv=None):
    """Run one command and return its exit code."""
    args = build_parser().parse_args(argv)
    return args.run(args)
