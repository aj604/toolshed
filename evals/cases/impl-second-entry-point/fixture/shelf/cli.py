import argparse

from shelf.commands import cleanup, items, lending, sheets, transfer


def build_parser():
    p = argparse.ArgumentParser(prog="shelf")
    p.add_argument("--file", required=True, help="the shelf file")
    sub = p.add_subparsers(dest="command", required=True)
    for module in (items, lending, cleanup, transfer, sheets):
        module.register(sub)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.run(args) or 0
