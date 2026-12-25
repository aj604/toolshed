import contextlib
import io
import tempfile
import time
import unittest
from pathlib import Path

from parcelroom.cli import main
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

    def test_reminder_after_three_days(self):
        self.room.take_in("4B", "Larkpost", "A3", 0)
        self.room.sweep(3 * DAY - 1)
        self.assertEqual(len(self.told), 1)
        self.room.sweep(3 * DAY)
        self.assertEqual(self.told[1:], [("4B", "Parcel 1 from Larkpost is still in the post room.")])

    def test_second_sweep_on_a_day_says_nothing(self):
        self.room.take_in("4B", "Larkpost", "A3", 0)
        self.room.sweep(3 * DAY)
        self.room.sweep(3 * DAY + 3600)
        self.assertEqual(len(self.told), 2)

    def test_at_most_three_reminders(self):
        p = self.room.take_in("4B", "Larkpost", "A3", 0)
        p["reminded"] = 3
        self.room.sweep(13 * DAY)
        self.assertEqual(len(self.told), 1)

    def test_goes_back_after_fourteen_days(self):
        p = self.room.take_in("4B", "Larkpost", "A3", 0)
        self.room.sweep(14 * DAY - 1)
        self.assertEqual(p["state"], "held")
        self.room.sweep(14 * DAY)
        self.assertEqual((p["state"], p["space"]), ("returned", None))
        self.assertIsNone(self.room.hand_over(1))

    def test_collected_parcel_is_left_alone(self):
        p = self.room.take_in("4B", "Larkpost", "A3", 0)
        self.room.hand_over(1)
        self.room.sweep(5 * DAY)
        self.room.sweep(20 * DAY)
        self.assertEqual((p["state"], len(self.told)), ("collected", 1))

    def test_list_shows_reminders_and_the_day_it_goes_back(self):
        self.room.take_in("4B", "Larkpost", "A3", 0)
        self.room.take_in("2A", "Larkpost", "A4", 0)
        self.room.hand_over(2)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["list", "--db", str(self.store.path)])
        first, second = out.getvalue().splitlines()
        self.assertIn("reminders=0", first)
        self.assertIn(time.strftime("back=%Y-%m-%d", time.localtime(14 * DAY)), first)
        self.assertNotIn("back=", second)
