# beacon

Keeps track of which devices in a building are reachable. A keeper thread pings every connected device in turn; see `docs/hub.md`.

## Testing

- One module: `python3 -m unittest tests.test_<module> -q` (seconds)
- Whole suite: `./scripts/suite.sh` runs every test while recorded traffic replays on the radio. It must pass before a PR.

Some tests run against the real clock.
