"""Reads and writes the invoice file."""
import json
from pathlib import Path

EMPTY = {"invoices": [], "schedules": []}


def load(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else json.loads(json.dumps(EMPTY))


def save(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + "\n")


def add_invoice(data, customer, amount_cents, date):
    number = max((i["number"] for i in data["invoices"]), default=0) + 1
    data["invoices"].append({"number": number, "customer": customer, "amount_cents": amount_cents, "date": date})
    return number
