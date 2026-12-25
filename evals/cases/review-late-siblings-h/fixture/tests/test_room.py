import tempfile
import unittest
from pathlib import Path

from parcelroom.room import Room
from parcelroom.store import Store

DAY = 86400


class RoomTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store = Store(Path(d.name) / "parcels.json")
        self.told = []
        self.room = Room(self.store, lambda flat, text: self.told.append((flat, text)))

    def test_take_in_tells_the_resident(self):
        p = self.room.take_in("4B", "Larkpost", "A3", 0)
        self.assertEqual((p["state"], p["space"]), ("held", "A3"))
        self.assertEqual(self.told, [("4B", "Parcel 1 from Larkpost is in the post room.")])

    def test_hand_over(self):
        self.room.take_in("4B", "Larkpost", "A3", 0)
        self.assertEqual(self.room.hand_over(1)["state"], "collected")
        self.assertIsNone(self.room.hand_over(1))
