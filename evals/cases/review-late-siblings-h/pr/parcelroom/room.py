"""What happens to a parcel between the courier and the resident."""

DAY = 86400
REMIND_AFTER = (3, 7, 12)      # days
RETURN_AFTER = 14


class Room:
    def __init__(self, store, tell):
        self.store, self.tell = store, tell

    def take_in(self, flat, courier, space, now):
        parcel = self.store.add(flat, courier, space, now)
        self.tell(flat, f"Parcel {parcel['id']} from {courier} is in the post room.")
        return parcel

    def hand_over(self, parcel_id):
        """Give a parcel to its resident. Returns it, or None when it isn't on a shelf."""
        parcel = self.store.get(parcel_id)
        if parcel is None or parcel["state"] != "held":
            return None
        parcel.update(state="collected", space=None)
        self.store.save()
        return parcel

    def sweep(self, now):
        """Remind residents about parcels they haven't collected, and send back the ones that are out of time."""
        for p in self.store.parcels:
            if p["state"] != "held":
                continue
            if now - p["arrived"] >= RETURN_AFTER * DAY:
                p.update(state="returned", space=None)
            elif p["reminded"] < len(REMIND_AFTER) and now - p["last_told"] >= REMIND_AFTER[p["reminded"]] * DAY:
                self.tell(p["flat"], f"Parcel {p['id']} from {p['courier']} is still in the post room.")
                p.update(reminded=p["reminded"] + 1, last_told=now)
        self.store.save()
