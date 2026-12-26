# parcel

An outbox: messages are written to a local file, then delivered to a server over a socket.

- `outbox/box.py`: the outbox, with `put` and `flush`
- `outbox/courier.py`: `SocketCourier`, which talks to the server
- `outbox/server.py`: the server
- `docs/contract.md`: what the outbox guarantees (planned)

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
