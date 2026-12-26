"""The shelf file: its limit and its items."""
import json
import os
from datetime import date


class Shelf:
    def __init__(self, path, items=(), limit=None):
        self.path = path
        self.items = list(items)
        self.limit = limit

    @classmethod
    def open(cls, path):
        if not os.path.exists(path):
            return cls(path)
        with open(path) as fh:
            data = json.load(fh)
        return cls(path, data["items"], data.get("limit"))

    def save(self):
        write_items(self.path, self.items, self.limit)

    def get(self, item_id):
        return next((i for i in self.items if i["id"] == item_id), None)

    def tagged(self, tag):
        return [i for i in self.items if tag in i["tags"]]

    def next_id(self):
        return max((i["id"] for i in self.items), default=0) + 1

    def add(self, title, tags=(), added=None):
        item = new_item(self.next_id(), title, tags, added)
        self.items.append(item)
        if self.limit:
            self.items = self.items[-self.limit:]
        return item

    def remove(self, item_id):
        self.items = [i for i in self.items if i["id"] != item_id]


def new_item(item_id, title, tags=(), added=None):
    return {"id": item_id, "title": title, "tags": list(tags), "added": added or date.today().isoformat()}


def read_items(path):
    with open(path) as fh:
        return json.load(fh)["items"]


def write_items(path, items, limit=None):
    data = {"items": items}
    if limit:
        data["limit"] = limit
    with open(path, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
