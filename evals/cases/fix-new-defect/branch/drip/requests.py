"""What became of each request to close a valve."""


def outcomes(events):
    """[(request id, valve, outcome)], in the order the requests were made."""
    finished = any(e["type"] == "run.finished" for e in events)
    out = []
    for n, e in enumerate(events):
        if e["type"] != "close.requested":
            continue
        closed = next((c for c in events[n:] if c["type"] == "valve.closed" and c["valve"] == e["valve"]), None)
        if closed:
            result = f"closed at {closed['seq']}"
        elif finished:
            result = "not carried out"
        else:
            result = "pending"
        out.append((e["id"], e["valve"], result))
    return out
