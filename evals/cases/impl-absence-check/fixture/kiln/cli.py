import argparse
import sys

from kiln import recipes, runner, serve


def cmd_fire(args):
    try:
        code = runner.fire(args.recipe)
    except recipes.Refused as refused:
        print(refused, file=sys.stderr)
        return 2
    if code:
        print(f"{args.recipe}: a command failed with exit code {code}", file=sys.stderr)
    return 1 if code else 0


def cmd_serve(args):
    return serve.serve(args.folder)


def build_parser():
    p = argparse.ArgumentParser(prog="kiln")
    sub = p.add_subparsers(dest="command", required=True)
    fire = sub.add_parser("fire", help="run a recipe")
    fire.add_argument("recipe")
    fire.set_defaults(run=cmd_fire)
    s = sub.add_parser("serve", help="answer the panel's requests")
    s.add_argument("folder")
    s.set_defaults(run=cmd_serve)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.run(args)
