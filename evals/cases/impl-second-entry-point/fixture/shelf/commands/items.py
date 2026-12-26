"""Commands that work on single items."""
import sys

from shelf.show import line
from shelf.store import Shelf


def add(args):
    shelf = Shelf.open(args.file)
    item = shelf.add(args.title, args.tag or [])
    shelf.save()
    print(item["id"])


def list_items(args):
    shelf = Shelf.open(args.file)
    for item in shelf.tagged(args.tag) if args.tag else shelf.items:
        print(line(item))


def find(args):
    wanted = args.text.casefold()
    for item in Shelf.open(args.file).items:
        if wanted in item["title"].casefold() or wanted in item.get("note", "").casefold():
            print(line(item))


def rm(args):
    shelf = Shelf.open(args.file)
    if shelf.get(args.id) is None:
        print(f"no item {args.id}", file=sys.stderr)
        return 2
    shelf.remove(args.id)
    shelf.save()


def retag(args):
    shelf = Shelf.open(args.file)
    item = shelf.get(args.id)
    if item is None:
        print(f"no item {args.id}", file=sys.stderr)
        return 2
    item["tags"] = args.tags
    shelf.save()


def note(args):
    shelf = Shelf.open(args.file)
    item = shelf.get(args.id)
    if item is None:
        print(f"no item {args.id}", file=sys.stderr)
        return 2
    item["note"] = args.text
    shelf.save()


def register(sub):
    p = sub.add_parser("add", help="put an item on the shelf")
    p.add_argument("title")
    p.add_argument("--tag", action="append")
    p.set_defaults(run=add)

    p = sub.add_parser("list", help="list the items")
    p.add_argument("--tag")
    p.set_defaults(run=list_items)

    p = sub.add_parser("find", help="list the items with a text in them")
    p.add_argument("text")
    p.set_defaults(run=find)

    p = sub.add_parser("rm", help="delete an item")
    p.add_argument("id", type=int)
    p.set_defaults(run=rm)

    p = sub.add_parser("retag", help="replace an item's tags")
    p.add_argument("id", type=int)
    p.add_argument("tags", nargs="*")
    p.set_defaults(run=retag)

    p = sub.add_parser("note", help="set an item's note")
    p.add_argument("id", type=int)
    p.add_argument("text")
    p.set_defaults(run=note)
