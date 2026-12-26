import argparse
import json

from ledger.batching import plan_batches
from ledger.model import Payout


def load(path):
    with open(path) as fh:
        return [Payout(**row) for row in json.load(fh)]


def cmd_batch(args):
    for n, batch in enumerate(plan_batches(load(args.file)), 1):
        print(f"batch {n}: {batch.currency} {batch.total_cents / 100:.2f} ({len(batch.payouts)} payouts)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="ledger")
    sub = p.add_subparsers(dest="command", required=True)
    batch = sub.add_parser("batch", help="plan the bank batches for a payouts file")
    batch.add_argument("--file", required=True)
    batch.set_defaults(run=cmd_batch)
    args = p.parse_args(argv)
    return args.run(args)
