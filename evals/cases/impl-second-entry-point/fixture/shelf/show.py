"""How items look on screen."""


def line(item):
    tags = f" [{', '.join(item['tags'])}]" if item["tags"] else ""
    out = f" (lent to {item['lent']})" if item.get("lent") else ""
    return f"{item['id']} {item['title']}{tags}{out}"


def table(rows):
    """Two columns, the first padded to its widest entry."""
    width = max((len(str(a)) for a, _ in rows), default=0)
    return "\n".join(f"{a!s:<{width}}  {b}" for a, b in rows)
