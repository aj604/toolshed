"""The `routing` table: what it may hold, how it is edited, and what it means. See docs/routing.md."""


class RoutingError(ValueError):
    """A problem at one path in the routing table."""

    def __init__(self, path, message):
        super().__init__(f"{path}: {message}")
        self.path = path


DELIVERY = ("push", "pull", "push_and_pull")
ROUTE_DEFAULTS = {"delivery": "push_and_pull", "max_message_bytes": 65536}


def check_route(name, route):
    path = f"routing.routes.{name}"
    if not isinstance(route, dict):
        return [RoutingError(path, "expected a table")]
    problems = [RoutingError(f"{path}.{key}", "unknown key") for key in route if key not in ("from", "to", *ROUTE_DEFAULTS)]
    problems += [RoutingError(f"{path}.{key}", "required") for key in ("from", "to") if key not in route]
    if route.get("delivery", "pull") not in DELIVERY:
        problems.append(RoutingError(f"{path}.delivery", "expected push, pull or push_and_pull"))
    return problems


def read(data):
    """(routes, problems). A route with a problem is reported and left out; the others still load."""
    routes, problems = {}, []
    for name, route in data.get("routing", {}).get("routes", {}).items():
        found = check_route(name, route)
        problems += found
        if not found:
            routes[name] = {**ROUTE_DEFAULTS, **route}
    return routes, problems


def set_value(data, path, value):
    """Set `routes.<name>.<key>`. Refuses a change that would leave the route invalid."""
    kind, name, key = path.split(".")
    route = dict(data.get("routing", {}).get(kind, {}).get(name, {}))
    route[key] = value
    found = [p for p in check_route(name, route) if p.path.endswith(f".{key}")]
    if found:
        raise found[0]
    data.setdefault("routing", {}).setdefault(kind, {}).setdefault(name, {})[key] = value


def unset(data, path):
    kind, name, key = path.split(".")
    data["routing"][kind][name].pop(key, None)


def explain(routes):
    """One line per route: what the receiver can pull and what is pushed to it."""
    lines = []
    for name, r in routes.items():
        pull = "nothing" if r["delivery"] == "push" else f"messages from {r['from']}"
        push = "nothing" if r["delivery"] == "pull" else f"messages from {r['from']}"
        lines.append(f"routes.{name}: {r['to']} can pull {pull}; pushed: {push}")
    return lines
