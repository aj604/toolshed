import json
import sys

from parcels import records

USAGE = "usage: python3 -m parcels show <id>"


def with_parcel(parcel_id, render):
    parcel = records.find(records.load(), parcel_id)
    if parcel is None:
        print(f"no parcel {parcel_id}", file=sys.stderr)
        return 1
    print(render(parcel))
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "show":
        return with_parcel(argv[1], lambda p: json.dumps(p, indent=2))
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
