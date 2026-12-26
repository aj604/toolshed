# The hub

One process has one hub, `beacon.hub.HUB`.

- `HUB.connect(name)` returns a `Device`. The keeper pings it from then on, until `HUB.disconnect(name)`.
- `device.last_ping` is the time of its last answer, or `None` before the first one.
- A new device gets its first ping within a second.
- Names are unique. Connecting a name twice raises `NameTaken`.
