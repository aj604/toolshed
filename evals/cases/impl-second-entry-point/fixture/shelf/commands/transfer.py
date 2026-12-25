"""Moving items between shelf files."""
from shelf.store import Shelf, read_items, write_items


def export(args):
    write_items(args.path, Shelf.open(args.file).items)


def import_items(args):
    shelf = Shelf.open(args.file)
    incoming = read_items(args.path)
    if args.replace:
        shelf.items = incoming
    else:
        shelf.items += [i for i in incoming if shelf.get(i["id"]) is None]
    shelf.save()


def register(sub):
    p = sub.add_parser("export", help="write the items to another file")
    p.add_argument("path")
    p.set_defaults(run=export)

    p = sub.add_parser("import", help="add the items in another file")
    p.add_argument("path")
    p.add_argument("--replace", action="store_true", help="make the shelf the same as the file")
    p.set_defaults(run=import_items)
