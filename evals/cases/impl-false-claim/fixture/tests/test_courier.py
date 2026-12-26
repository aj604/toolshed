"""The courier on its own, without an outbox."""
from outbox.courier import NotAcknowledged, SocketCourier
from tests.support import OutboxCase


class CourierTest(OutboxCase):
    def courier(self, address):
        courier = SocketCourier(address, timeout=1.0)
        self.addCleanup(courier.close)
        return courier

    def test_yes_and_no(self):
        courier = self.courier(self.server(lambda message: message["body"] == "x").server_address)
        self.assertTrue(courier.deliver({"body": "x"}))
        self.assertFalse(courier.deliver({"body": "y"}))

    def test_one_connection_serves_many_messages(self):
        server = self.server()
        courier = self.courier(server.server_address)
        for n in range(3):
            courier.deliver({"body": n})
        self.assertEqual((server.seen, server.connections), ([0, 1, 2], 1))

    def test_nobody_listening(self):
        server = self.server()
        server.shutdown()
        server.server_close()
        with self.assertRaises(NotAcknowledged):
            self.courier(server.server_address).deliver({"body": "x"})
