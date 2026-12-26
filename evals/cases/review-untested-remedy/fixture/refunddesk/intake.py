"""Where shops hand in refunds."""

PLACES = 3


def take(day, call, screen, now):
    """Screen one call from a shop (docs/shops.md), and give the refund a place at the desk or park it."""
    desk = day.desk()
    full = len(desk["queue"]) >= PLACES
    seen = day.append(now, "screened", ref=call["ref"], amount=call["amount"], note=screen(call), by="overflow" if full else "screener")
    refund = {"id": f"R-{desk['next']}", "ref": call["ref"], "amount": call["amount"], "since": now}
    desk["next"] += 1
    if full:
        desk["parked"].append(refund)
    else:
        desk["queue"].append(refund)
        day.append(now, "queued", id=refund["id"], ref=refund["ref"], screened=seen["seq"])
    day.save(desk)
    return refund["id"]
