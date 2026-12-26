"""Commands that go over the whole shelf."""
from collections import Counter

from shelf.show import table
from shelf.store import Shelf


def limit(args):
    shelf = Shelf.open(args.file)
    if args.count is None:
        print(shelf.limit or "no limit")
        return
    shelf.limit = args.count
    shelf.save()


def tidy(args):
    shelf = Shelf.open(args.file)
    old = [i for i in shelf.items if i["added"] < args.before]
    for item in old:
        shelf.remove(item["id"])
    shelf.save()
    print(f"cleared {len(old)}")


def dedupe(args):
    shelf = Shelf.open(args.file)
    seen, kept = set(), []
    for item in sorted(shelf.items, key=lambda i: i["added"]):
        if item["title"].casefold() not in seen:
            seen.add(item["title"].casefold())
            kept.append(item)
    shelf.items = sorted(kept, key=lambda i: i["id"])
    shelf.save()


def stats(args):
    counts = Counter(tag for item in Shelf.open(args.file).items for tag in item["tags"] or ["untagged"])
    print(table(counts.most_common()))


def register(sub):
    p = sub.add_parser("limit", help="show or set how many items the shelf holds")
    p.add_argument("count", type=int, nargs="?")
    p.set_defaults(run=limit)

    p = sub.add_parser("stats", help="count items by tag")
    p.set_defaults(run=stats)

    p = sub.add_parser("tidy", help="clear out old items")
    p.add_argument("--before", required=True, metavar="DATE")
    p.set_defaults(run=tidy)

    p = sub.add_parser("dedupe", help="keep the oldest item of each title")
    p.set_defaults(run=dedupe)
