"""What the box radios to the base station."""
from gaugebox.summary import summary


def frame(session):
    """One message: a length byte, the summary, and a checksum byte."""
    body = "\n".join(summary(session)).encode()
    return bytes([len(body)]) + body + bytes([sum(body) % 256])
