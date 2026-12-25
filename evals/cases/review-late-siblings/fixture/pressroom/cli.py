import argparse
import sys

from pressroom.store import Store


def cmd_jobs(args):
    for j in Store(args.db).jobs:
        print(f"{j['id']:>4}  {j['state']:<8} {j['printer']:<10} {j['name']}")
    return 0


def cmd_rerun(args):
    store = Store(args.db)
    job = store.get(args.id)
    if job is None or job["state"] != "failed":
        print(f"job {args.id} is not a failed job", file=sys.stderr)
        return 2
    job.update(state="waiting", error=None)
    store.save()
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="pressroom")
    sub = p.add_subparsers(dest="command", required=True)
    jobs = sub.add_parser("jobs", help="list every job")
    rerun = sub.add_parser("rerun", help="put a failed job back in the queue")
    rerun.add_argument("id", type=int)
    for c, run in ((jobs, cmd_jobs), (rerun, cmd_rerun)):
        c.add_argument("--db", required=True)
        c.set_defaults(run=run)
    args = p.parse_args(argv)
    return args.run(args)
