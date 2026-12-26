"""What one flush takes, and when it stops."""
from tests.support import OutboxCase, RecordingCourier


class FlushTest(OutboxCase):
    def test_flush_to_a_server_shares_between_recipients(self):
        box, server = self.connected()
        box.put("ann", "a1")
        box.put("bob", "b1")
        box.flush()
        self.assertCountEqual(server.seen, ["a1", "b1"])
        self.assertEqual(box.queued(), [])

        box, server = self.scripted(lambda message: True)
        for body in ("a2", "a3", "a4"):
            box.put("ann", body)
        box.put("bob", "b2")
        box.flush()
        self.assertEqual(server.seen, ["a2", "b2", "a3", "a4"])

    def test_silent_recipient_does_not_hold_back_the_others(self):
        courier = RecordingCourier(lambda message: None if message["recipient"] == "ann" else True)
        box = self.outbox(courier)
        first = box.put("ann", "a1")
        second = box.put("ann", "a2")
        sent = box.put("bob", "b1")
        self.assertEqual(box.flush(), [sent])
        self.assertEqual(box.queued(), [first, second])

    def test_budget_leaves_the_rest_for_the_next_flush_to_a_server(self):
        now = [0.0]

        def slow(message):
            now[0] += 4
            return True

        box = self.outbox(RecordingCourier(slow), clock=lambda: now[0])
        ids = [box.put("ann", str(n)) for n in range(5)]
        self.assertEqual(box.flush(budget=10), ids[:3])
        self.assertEqual(box.queued(), ids[3:])

        box, server = self.connected()
        self.assertEqual(box.flush(), ids[3:])
        self.assertEqual(server.seen, ["3", "4"])

    def test_no_budget_left_takes_nothing(self):
        courier = RecordingCourier()
        box = self.outbox(courier)
        id = box.put("ann", "one")
        self.assertEqual(box.flush(budget=0), [])
        self.assertEqual((box.queued(), courier.seen), ([id], []))

    def test_empty_outbox(self):
        box, server = self.connected()
        self.assertEqual((box.flush(), server.seen), ([], []))
