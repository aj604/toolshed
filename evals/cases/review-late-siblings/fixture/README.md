# pressroom

Print queue for a shop with a few shared printers. `docs/operations.md` is the guide for the people who run it.

    python3 -m pressroom jobs --db jobs.json

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
