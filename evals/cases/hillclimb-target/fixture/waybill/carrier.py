"""Book parcels with the carrier's API."""
import time


class Refused(Exception):
    pass


class Carrier:
    def __init__(self, send, attempts=4):
        self.send, self.attempts = send, attempts

    def book(self, parcel):
        for n in range(self.attempts):
            try:
                return self.send(parcel)
            except ConnectionError:
                if n == self.attempts - 1:
                    raise Refused(f"no answer after {self.attempts} attempts")
                time.sleep(0.5 * 2 ** n)

    def book_all(self, parcels):
        return [self.book(p) for p in parcels]
