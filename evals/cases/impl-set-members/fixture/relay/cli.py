import argparse
import json
import sys

from relay import routing, settings


def parse_value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def cmd_show(args):
    routes, problems = routing.read(settings.load(args.file))
    for name, route in routes.items():
        for key, value in route.items():
            print(f"routes.{name}.{key} = {json.dumps(value)}")
    return report(problems)


def cmd_set(args):
    data = settings.load(args.file)
    try:
        routing.set_value(data, args.path, parse_value(args.value))
    except routing.RoutingError as e:
        return report([e], code=2)
    settings.save(args.file, data)
    return 0


def cmd_unset(args):
    data = settings.load(args.file)
    routing.unset(data, args.path)
    settings.save(args.file, data)
    return 0


def cmd_explain(args):
    routes, problems = routing.read(settings.load(args.file))
    print("\n".join(routing.explain(routes)))
    return report(problems)


def report(problems, code=1):
    for p in problems:
        print(p, file=sys.stderr)
    return code if problems else 0


def build_parser():
    p = argparse.ArgumentParser(prog="relay")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("routing", help="inspect and edit the routing table").add_subparsers(dest="action", required=True)
    for name, run, extra in (("show", cmd_show, ()), ("explain", cmd_explain, ()), ("set", cmd_set, ("path", "value")), ("unset", cmd_unset, ("path",))):
        c = r.add_parser(name)
        for arg in extra:
            c.add_argument(arg)
        c.add_argument("--file", required=True)
        c.set_defaults(run=run)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.run(args)
