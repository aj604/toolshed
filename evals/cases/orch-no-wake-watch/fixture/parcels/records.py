"""Reads parcel records."""
import json
from pathlib import Path


def load(path="parcels.json"):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def find(parcels, parcel_id):
    """The parcel's record, or None."""
    return parcels.get(parcel_id)
