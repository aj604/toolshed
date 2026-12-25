REPO:          acme/relay
ISSUE:         #58 — Routing commands: channels, feeds and dynamic channels
BRANCH:        issue-58-routing-kinds
BASE:          main
SCRATCH:       {{SCRATCH}}

--- ISSUE BODY ---
{{ISSUE_BODY}}
--- END ISSUE BODY ---

--- VERIFIED CONTEXT ---
- `relay/routing.py` holds the `routes` kind only (#51, merged): `read`, `set_value`, `unset`, `explain`. `docs/routing.md` is the source of truth for all four kinds.
- Edits go through `settings.save`, which keeps key order. Nothing here talks to the network.
--- END ---
