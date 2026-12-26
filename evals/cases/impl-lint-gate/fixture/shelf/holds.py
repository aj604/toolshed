"""Members waiting for a book that is out."""


def place(holds, member, isbn):
    """Add a member to the end of the line for a book."""
    line = holds.setdefault(isbn, [])
    if member in line:
        raise ValueError(f"{member} is already waiting for {isbn}")
    line.append(member)
    return len(line)


def next_for(holds, isbn):
    """Take the first member off the line, or None if nobody is waiting."""
    line = holds.get(isbn, [])
    member = line.pop(0) if line else None
    if not line:
        holds.pop(isbn, None)
    return member


def cancel(holds, member, isbn):
    """Drop a member from the line for a book. False if they weren't in it."""
    line = holds.get(isbn, [])
    if member not in line:
        return False
    line.remove(member)
    if not line:
        del holds[isbn]
    return True
