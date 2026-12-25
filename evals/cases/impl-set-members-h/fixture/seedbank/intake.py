"""What a record may hold, and what it means for whoever handles the packet. See docs/intake.md."""


class Problem(ValueError):
    """Something wrong with one field of one record."""

    def __init__(self, where, message):
        super().__init__(f"{where}: {message}")
        self.where = where


LOANS = ("open", "swap", "closed")
WHOLE = ("retest_days", "send_max")
SEED_DEFAULTS = {"loans": "open", "retest_days": 1825, "send_max": 48}


def check_seed(rid, fields):
    problems = [Problem(f"{rid}.{f}", "unknown field") for f in fields if f not in ("taxon", "origin", *SEED_DEFAULTS)]
    problems += [Problem(f"{rid}.{f}", "required") for f in ("taxon", "origin") if not fields.get(f)]
    if fields.get("loans", "open") not in LOANS:
        problems.append(Problem(f"{rid}.loans", "expected open, swap or closed"))
    problems += [Problem(f"{rid}.{f}", "expected a whole number") for f in WHOLE if f in fields and not fields[f].isdigit()]
    return problems


def read(rows):
    """({id: fields}, problems). A record with a problem is reported and left out; the others still load."""
    records, problems = {}, []
    for _, kind, rid, fields in rows:
        found = check_seed(rid, fields) if kind == "seed" else [Problem(rid, f"unknown kind {kind}")]
        problems += found
        if not found:
            records[rid] = {**SEED_DEFAULTS, **{f: int(v) if f in WHOLE else v for f, v in fields.items()}}
    return records, problems


def amend(kind, rid, fields, field, value):
    """The record's fields with one changed, or dropped when `value` is empty. Refuses a change that leaves that field wrong."""
    new = {f: v for f, v in fields.items() if f != field} if value == "" else {**fields, field: value}
    found = [p for p in check_seed(rid, new) if p.where == f"{rid}.{field}"]
    if found:
        raise found[0]
    return new


def label(rid, r):
    """The line printed on the packet."""
    loans = {"open": f"anyone may ask, at most {r['send_max']} pieces", "swap": f"in exchange only, at most {r['send_max']} pieces", "closed": "not for loan"}[r["loans"]]
    return f"{rid} {r['taxon']}: test again after {r['retest_days']} days; {loans}"
