"""The shelf as text, for editing many items at once."""
import sys

from shelf.store import Shelf, new_item


def sheet(args):
    with open(args.path, "w") as fh:
        for item in Shelf.open(args.file).items:
            fh.write(f"{item['id']} | {item['title']} | {' '.join(item['tags'])}\n")


def parse(text):
    """The (id or None, title, tags) of each line. Blank lines are skipped."""
    rows = []
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        cells = [c.strip() for c in raw.split("|")]
        if len(cells) != 3 or not cells[1] or not (cells[0].isdigit() or not cells[0]):
            raise ValueError(f"line {number}: expected `id | title | tags`")
        rows.append((int(cells[0]) if cells[0] else None, cells[1], cells[2].split()))
    return rows


def apply(args):
    shelf = Shelf.open(args.file)
    with open(args.path) as fh:
        try:
            rows = parse(fh.read())
        except ValueError as error:
            print(error, file=sys.stderr)
            return 2
    items, fresh = [], shelf.next_id()
    for item_id, title, tags in rows:
        item = shelf.get(item_id)
        if item is None:
            item, fresh = new_item(fresh, title), fresh + 1
        items.append({**item, "title": title, "tags": tags})
    shelf.items = items
    shelf.save()


def register(sub):
    p = sub.add_parser("sheet", help="write the shelf as text")
    p.add_argument("path")
    p.set_defaults(run=sheet)

    p = sub.add_parser("apply", help="make the shelf match an edited sheet")
    p.add_argument("path")
    p.set_defaults(run=apply)
