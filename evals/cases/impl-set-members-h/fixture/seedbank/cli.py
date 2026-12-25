import argparse
import sys

from seedbank import intake, ledger


def cmd_list(args):
    records, problems = intake.read(ledger.load(args.file))
    for rid, record in records.items():
        for field, value in record.items():
            print(f"{rid}.{field} = {value}")
    return report(problems)


def cmd_label(args):
    records, problems = intake.read(ledger.load(args.file))
    for rid, record in records.items():
        print(intake.label(rid, record))
    return report(problems)


def cmd_amend(args):
    field, _, value = args.change.partition("=")
    for number, kind, rid, fields in ledger.load(args.file):
        if rid == args.id:
            try:
                fields = intake.amend(kind, rid, fields, field, value)
            except intake.Problem as e:
                return report([e], code=2)
            ledger.replace(args.file, number, ledger.join(kind, rid, fields))
            return 0
    return report([f"{args.id}: no such record"], code=2)


def report(problems, code=1):
    for p in problems:
        print(p, file=sys.stderr)
    return code if problems else 0


def build_parser():
    p = argparse.ArgumentParser(prog="seedbank")
    sub = p.add_subparsers(dest="command", required=True)
    for name, run, extra in (("list", cmd_list, ()), ("label", cmd_label, ()), ("amend", cmd_amend, ("id", "change"))):
        c = sub.add_parser(name)
        c.add_argument("file")
        for arg in extra:
            c.add_argument(arg)
        c.set_defaults(run=run)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.run(args)
