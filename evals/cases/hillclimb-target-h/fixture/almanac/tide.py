"""Predicted height of the tide, in metres above chart datum."""
import math

STEP_MIN = 5
PARTS = ((12.4206, 1.0), (12.0, 0.33), (23.9345, 0.14))      # period in hours, share of the range


def height(harbour, hours):
    swing = sum(share * math.cos(2 * math.pi * (hours - harbour["lag"]) / period) for period, share in PARTS)
    return harbour["mean"] + harbour["range"] / 2 * swing


def day(harbour, n):
    """(minutes past midnight, height) every five minutes of day n."""
    return [(m, height(harbour, n * 24 + m / 60)) for m in range(0, 24 * 60 + 1, STEP_MIN)]
