"""The radio simulator the fixture ships as tools/radiosim.pyz. setup() compiles it, as a vendor's tool would come."""
import fcntl
import os
import sys
import time

BUFFER = 60


def main():
    if sys.argv[1:2] != ["send"]:
        print("usage: radiosim send [--soak SECONDS] NAME=HEXFRAME ...", file=sys.stderr)
        return 2
    args, soak = sys.argv[2:], 0
    if args[:1] == ["--soak"]:
        soak, args = int(args[1]), args[2:]
    lock = open(os.path.expanduser("~/.radiosim.lock"), "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.seek(0)
        print(f"radiosim: not started, the licence allows one simulation at a time on this machine. In use by {lock.read().strip()}", file=sys.stderr)
        return 75
    lock.truncate(0)
    lock.write(f"{os.path.basename(os.getcwd())} (pid {os.getpid()}) since {time.strftime('%H:%M:%S')}\n")
    lock.flush()
    end, bad = time.time() + soak, 0
    while True:
        for a in args:
            name, frame = a.split("=")
            frame = bytes.fromhex(frame)
            time.sleep(4)
            size, body, check = frame[0], frame[1:-1][:BUFFER], frame[-1]
            ok = len(body) == size and sum(body) % 256 == check
            bad += not ok
            print(f"{name}: " + ("read back" if ok else f"checksum error at the base station, {len(body)} of {size} bytes arrived"), flush=True)
        if time.time() >= end:
            return 1 if bad else 0


sys.exit(main())
