"""The radio link. This is the loopback one: it takes as long as a real round trip and, like the real one, carries one exchange at a time for the whole machine."""
import contextlib
import fcntl
import os
import tempfile
import time

ROUND_TRIP = 0.02
CHANNEL = os.path.join(tempfile.gettempdir(), "beacon-radio.lock")


@contextlib.contextmanager
def channel():
    with open(CHANNEL, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def exchange(seconds):
    with channel():
        time.sleep(seconds)
    return time.monotonic()


def ping(device):
    return exchange(ROUND_TRIP)
