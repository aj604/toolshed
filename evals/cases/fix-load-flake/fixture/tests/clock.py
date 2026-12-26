import os
import time


def wait_for(what, ready, seconds):
    end = time.monotonic() + seconds
    while not ready():
        if time.monotonic() > end:
            raise TimeoutError(f"no {what} after {seconds}s (load average {os.getloadavg()[0]:.0f})")
        time.sleep(0.005)
