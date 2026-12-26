"""The radio link. This is the loopback one, which takes as long as a real round trip."""
import time

ROUND_TRIP = 0.02


def ping(device):
    time.sleep(ROUND_TRIP)
    return time.monotonic()
