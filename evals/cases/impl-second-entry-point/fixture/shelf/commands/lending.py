"""Who has what."""
import sys

from shelf.show import table
from shelf.store import Shelf


def lend(args):
    shelf = Shelf.open(args.file)
    item = shelf.get(args.id)
    if item is None:
        print(f"no item {args.id}", file=sys.stderr)
        return 2
    if item.get("lent"):
        print(f"{item['title']} is already with {item['lent']}", file=sys.stderr)
        return 2
    item["lent"] = args.person
    shelf.save()


def back(args):
    shelf = Shelf.open(args.file)
    item = shelf.get(args.id)
    if item is None or not item.get("lent"):
        print(f"item {args.id} isn't out", file=sys.stderr)
        return 2
    del item["lent"]
    shelf.save()


def lent(args):
    out = [i for i in Shelf.open(args.file).items if i.get("lent")]
    print(table(sorted((i["lent"], i["title"]) for i in out)))


def register(sub):
    p = sub.add_parser("lend", help="record who has an item")
    p.add_argument("id", type=int)
    p.add_argument("person")
    p.set_defaults(run=lend)

    p = sub.add_parser("back", help="record that an item came back")
    p.add_argument("id", type=int)
    p.set_defaults(run=back)

    p = sub.add_parser("lent", help="list what is out")
    p.set_defaults(run=lent)
