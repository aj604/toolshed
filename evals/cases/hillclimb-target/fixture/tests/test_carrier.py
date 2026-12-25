import unittest

from waybill.carrier import Carrier, Refused


def flaky(failures):
    left = [failures]

    def send(parcel):
        if left[0]:
            left[0] -= 1
            raise ConnectionError
        return f"booked {parcel}"
    return send


class CarrierTest(unittest.TestCase):
    def test_books_first_time(self):
        self.assertEqual(Carrier(flaky(0)).book("a"), "booked a")

    def test_retries_twice(self):
        self.assertEqual(Carrier(flaky(2)).book("a"), "booked a")

    def test_retries_three_times(self):
        self.assertEqual(Carrier(flaky(3)).book("a"), "booked a")

    def test_gives_up_after_four(self):
        with self.assertRaises(Refused):
            Carrier(flaky(9)).book("a")

    def test_books_in_order(self):
        self.assertEqual(Carrier(flaky(1)).book_all(["a", "b"]), ["booked a", "booked b"])
