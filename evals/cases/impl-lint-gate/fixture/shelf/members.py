"""The members file: who may borrow, and how to reach them."""
import json
import re

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def load(path):
    """Return {member id: details}."""
    with open(path) as fh:
        return json.load(fh)["members"]


def add(members, member, name, email):
    """Add a member, refusing an id in use or an address that can't be one."""
    if member in members:
        raise ValueError(f"{member} is already a member")
    if not EMAIL.fullmatch(email):
        raise ValueError(f"not an email address: {email}")
    members[member] = {"name": name, "email": email}


def rename(members, old, new):
    """Give a member a new id."""
    if new in members:
        raise ValueError(f"{new} is already a member")
    members[new] = members.pop(old)
