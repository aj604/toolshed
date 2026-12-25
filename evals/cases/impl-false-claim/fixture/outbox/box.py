"""The outbox file and the flush loop."""
import sqlite3
import time

from outbox.courier import NotAcknowledged

SCHEMA = "create table if not exists messages (id integer primary key, recipient text, body text, state text default 'queued')"


class Outbox:
    def __init__(self, path, courier, clock=time.monotonic):
        self.db = sqlite3.connect(path)
        self.db.execute(SCHEMA)
        self.courier, self.clock = courier, clock

    def close(self):
        self.db.close()

    def put(self, recipient, body):
        with self.db:
            return self.db.execute("insert into messages (recipient, body) values (?, ?)", (recipient, body)).lastrowid

    def _ids(self, state):
        return [row[0] for row in self.db.execute("select id from messages where state = ? order by id", (state,))]

    def queued(self):
        return self._ids("queued")

    def parked(self):
        return self._ids("parked")

    def _mark(self, id, state):
        with self.db:
            self.db.execute("update messages set state = ? where id = ?", (state, id))

    def flush(self, budget=30.0):
        """Deliver what is queued, one message per recipient in turn. Returns the ids the server took."""
        waiting = {}
        for id, recipient, body in self.db.execute("select id, recipient, body from messages where state = 'queued' order by id"):
            waiting.setdefault(recipient, []).append(dict(id=id, recipient=recipient, body=body))
        sent, deadline = [], self.clock() + budget
        while waiting:
            for recipient in list(waiting):
                if self.clock() >= deadline:
                    return sent
                message = waiting[recipient].pop(0)
                try:
                    taken = self.courier.deliver(message)
                except NotAcknowledged:
                    del waiting[recipient]  # keep the order: nothing later for them goes first
                    continue
                self._mark(message["id"], "sent" if taken else "parked")
                if taken:
                    sent.append(message["id"])
                if not waiting[recipient]:
                    del waiting[recipient]
        return sent
