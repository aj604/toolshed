"""What happens to a parcel between the courier and the resident."""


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
