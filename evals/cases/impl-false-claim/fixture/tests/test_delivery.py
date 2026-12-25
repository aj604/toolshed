"""What the outbox delivers, and what it keeps."""
from outbox.box import Outbox
from outbox.courier import SocketCourier
from tests.support import OutboxCase


class DeliveryTest(OutboxCase):
    def test_messages_arrive_in_order(self):
        box, server = self.connected()
        for body in ("one", "two", "three"):
            box.put("ann", body)
        box.flush()
        self.assertEqual(server.seen, ["one", "two", "three"])

    def test_acknowledged_message_is_not_sent_again(self):
        box, server = self.connected()
        box.put("ann", "one")
        box.flush()
        box.flush()
        self.assertEqual(server.seen, ["one"])

    def test_unacknowledged_message_goes_again(self):
        up = []
        box, server = self.scripted(lambda message: True if up else None)
        id = box.put("ann", "one")
        self.assertEqual(box.flush(), [])
        self.assertEqual(box.queued(), [id])
        up.append(True)
        self.assertEqual(box.flush(), [id])
        self.assertEqual(server.seen[-1], "one")

    def test_refused_message_is_parked(self):
        box, server = self.connected()
        empty, good = box.put("ann", ""), box.put("ann", "good")
        self.assertEqual(box.flush(), [good])
        self.assertEqual((box.parked(), server.seen), ([empty], ["good"]))

    def test_silent_server_leaves_the_message_queued(self):
        box, server = self.silent()
        id = box.put("ann", "one")
        self.assertEqual(box.flush(), [])
        self.assertEqual((box.queued(), server.seen), ([id], ["one"]))

    def test_next_process_delivers_what_is_left(self):
        first = self.outbox(None)
        first.put("ann", "one")
        first.close()
        server = self.server_process()
        courier = SocketCourier(server.server_address)
        self.addCleanup(courier.close)
        second = Outbox(self.path, courier)
        self.addCleanup(second.close)
        second.flush()
        self.assertEqual(server.seen, ["one"])
