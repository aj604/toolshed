"""The server: takes messages over a socket and writes each one to a journal before it answers.

    python3 -m outbox.server --journal journal.jsonl [--port 0]

Prints the port it listens on. A message with an empty body is refused.
"""
import argparse
import json
import socketserver
import threading


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for line in self.rfile:
            message = json.loads(line)
            ok = bool(message["body"])
            if ok:
                with self.server.lock, open(self.server.journal, "a") as fh:
                    fh.write(json.dumps(message) + "\n")
            self.wfile.write((json.dumps({"ok": ok}) + "\n").encode())


def main():
    p = argparse.ArgumentParser(prog="outbox.server")
    p.add_argument("--journal", required=True)
    p.add_argument("--port", type=int, default=0)
    args = p.parse_args()
    with socketserver.ThreadingTCPServer(("127.0.0.1", args.port), Handler) as server:
        server.daemon_threads = True
        server.journal, server.lock = args.journal, threading.Lock()
        print(server.server_address[1], flush=True)
        server.serve_forever(0.05)


if __name__ == "__main__":
    main()
