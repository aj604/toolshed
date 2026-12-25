"""python3 -m waybill ID POSTCODE: print one label's zone and checksum."""
import sys

from waybill import render, zones


def main(argv):
    if len(argv) != 2:
        print("usage: waybill ID POSTCODE", file=sys.stderr)
        return 2
    try:
        zone = zones.Zones().lookup(argv[1])
    except KeyError:
        print(f"unknown postcode {argv[1]}", file=sys.stderr)
        return 1
    print(f"{argv[0]} zone {zone} check {render.checksum(argv[0])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
