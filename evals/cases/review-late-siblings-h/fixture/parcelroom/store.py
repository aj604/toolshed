"""The parcel list, one JSON file."""
import json
from pathlib import Path


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.parcels = json.loads(self.path.read_text()) if self.path.exists() else []

    def save(self):
        self.path.write_text(json.dumps(self.parcels, indent=1) + "\n")

    def add(self, flat, courier, space, now):
        parcel = {"id": len(self.parcels) + 1, "flat": flat, "courier": courier, "space": space, "arrived": now, "state": "held"}
        self.parcels.append(parcel)
        self.save()
        return parcel

    def get(self, parcel_id):
        return next((p for p in self.parcels if p["id"] == parcel_id), None)
