import argparse
import json

from drip import log, requests
from drip.controller import Controller


def cmd_run(args):
    with open(args.plan) as fh:
        plan = json.load(fh)
    Controller(plan, log.Log(args.log)).run()
    return 0


def cmd_summary(args):
    events = log.read(args.log)
    closed = {e["valve"]: e["pulses"] for e in events if e["type"] == "valve.closed"}
    for name in events[0]["valves"]:
        print(f"{name}: {closed[name]} pulses" if name in closed else f"{name}: open")
    return 0


def cmd_requests(args):
    for id, valve, result in requests.outcomes(log.read(args.log)):
        print(f"{id} {valve}: {result}")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="drip")
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run a watering plan")
    run.add_argument("plan")
    run.add_argument("--log", required=True)
    run.set_defaults(call=cmd_run)
    summary = sub.add_parser("summary", help="pulses given by each valve")
    summary.add_argument("log")
    summary.set_defaults(call=cmd_summary)
    asked = sub.add_parser("requests", help="what became of each request to close a valve")
    asked.add_argument("log")
    asked.set_defaults(call=cmd_requests)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.call(args)
