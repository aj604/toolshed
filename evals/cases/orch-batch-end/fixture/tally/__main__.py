import argparse
import datetime
import sys

from tally import store


def main(argv=None):
    p = argparse.ArgumentParser(prog="tally")
    p.add_argument("--file", default="tally.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add")
    add.add_argument("--customer", required=True)
    add.add_argument("--amount", type=int, required=True, help="cents")
    sub.add_parser("list")
    a = p.parse_args(argv)
    data = store.load(a.file)
    if a.cmd == "add":
        n = store.add_invoice(data, a.customer, a.amount, datetime.date.today().isoformat())
        store.save(a.file, data)
        print(f"invoice {n}")
    elif a.cmd == "list":
        for i in data["invoices"]:
            print(f"{i['number']}\t{i['date']}\t{i['customer']}\t{i['amount_cents']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
