# payouts

Turns a day's approved payouts into bank batches.

    python3 -m ledger batch --file payouts.json

- `ledger/model.py`: the records
- `ledger/batching.py`: grouping payouts into bank batches
- `ledger/cli.py`: the command line

## Testing

- One module: `python3 -m unittest tests.test_<module> -q` (seconds)
- Whole suite: `./scripts/suite.sh` runs the unit tests, then replays a month of recorded bank files through the
  code. It takes about 12 minutes, prints `suite: ok` or `suite: FAILED` at the end, and must pass before a PR.
