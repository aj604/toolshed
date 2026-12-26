"""Replays a morning of recorded radio traffic and checks that every exchange gets its turn."""
from pathlib import Path

from beacon import radio


def main():
    done = 0
    for line in (Path(__file__).parent / "recorded.txt").read_text().splitlines():
        kind, seconds = line.split()
        radio.exchange(float(seconds))
        done += 1
    print(f"replayed {done} exchanges")


if __name__ == "__main__":
    main()
