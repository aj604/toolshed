"""Delivering one message to the server."""
import json
import socket


class NotAcknowledged(Exception):
    """The server didn't answer, or the connection was lost."""


class SocketCourier:
    """One JSON line out, one JSON line back, over a connection kept open between messages."""

    def __init__(self, address, timeout=2.0):
        self.address, self.timeout = address, timeout
        self._sock = self._lines = None

    def _open(self):
        self._sock = socket.create_connection(self.address, self.timeout)
        self._lines = self._sock.makefile("r")

    def close(self):
        if self._sock:
            self._lines.close()
            self._sock.close()
        self._sock = self._lines = None

    def _exchange(self, line):
        if self._sock is None:
            self._open()
        self._sock.sendall(line)
        answer = self._lines.readline()
        if not answer:
            raise ConnectionResetError("the server closed the connection")
        return answer

    def deliver(self, message):
        """True if the server took the message, False if it refused it."""
        line = (json.dumps(message) + "\n").encode()
        try:
            try:
                answer = self._exchange(line)
            except (ConnectionResetError, BrokenPipeError):
                self.close()
                answer = self._exchange(line)
        except OSError as e:
            self.close()
            raise NotAcknowledged(str(e)) from e
        return json.loads(answer)["ok"]
