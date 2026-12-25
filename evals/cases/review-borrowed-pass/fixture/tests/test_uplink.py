import unittest

from gaugebox.summary import summary
from gaugebox.uplink import frame


class FrameTest(unittest.TestCase):
    def test_length_body_checksum(self):
        session = {"station": "harbour", "readings": [{"at": 0, "c": 3.2}, {"at": 600, "c": 9}]}
        message = frame(session)
        self.assertEqual(message[1:-1].decode().split("\n"), summary(session))
        self.assertEqual(message[0], len(message) - 2)
        self.assertEqual(message[-1], sum(message[1:-1]) % 256)
