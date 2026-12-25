"""Shared by the outbox tests."""
import json
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest

from outbox.box import Outbox
from outbox.courier import NotAcknowledged, SocketCourier


class ServerProcess:
    """`python3 -m outbox.server` in its own process."""

    def __init__(self, journal):
        self.journal = journal
        self.process = subprocess.Popen([sys.executable, "-m", "outbox.server", "--journal", journal], stdout=subprocess.PIPE, text=True)
        self.server_address = ("127.0.0.1", int(self.process.stdout.readline()))

    @property
    def seen(self):
        if not os.path.exists(self.journal):
            return []
        with open(self.journal) as fh:
            return [json.loads(line)["body"] for line in fh]

    def stop(self):
        self.process.kill()
        self.process.wait()
        self.process.stdout.close()


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.server.connections += 1
        for line in self.rfile:
            message = json.loads(line)
            self.server.seen.append(message["body"])
            answer = self.server.script(message)
            if answer is None:
                return
            self.wfile.write((json.dumps({"ok": answer}) + "\n").encode())


class RecordingCourier:
    """Keeps what it is given and answers from a script."""

    def __init__(self, script=lambda message: True):
        self.seen, self.script = [], script

    def deliver(self, message):
        self.seen.append(message["body"])
        answer = self.script(message)
        if answer is None:
            raise NotAcknowledged("no answer")
        return answer


class OutboxCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "outbox.db")

    def server_process(self):
        server = ServerProcess(self.path + ".journal")
        self.addCleanup(server.stop)
        return server

    def server(self, script=lambda message: True):
        """A listener on a free port. `script` answers each message; None hangs up."""
        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Handler)
        server.daemon_threads = True
        server.seen, server.script, server.connections = [], script, 0
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def outbox(self, courier, **kw):
        box = Outbox(self.path, courier, **kw)
        self.addCleanup(box.close)
        return box

    def _joined(self, server):
        courier = SocketCourier(server.server_address)
        self.addCleanup(courier.close)
        return self.outbox(courier), server

    def connected(self):
        """An outbox and the server process it delivers to."""
        return self._joined(self.server_process())

    def scripted(self, script):
        """An outbox and a listener that answers it from a script."""
        return self._joined(self.server(script))

    def silent(self):
        """An outbox whose server never answers."""
        courier = RecordingCourier(lambda message: None)
        return self.outbox(courier), courier
