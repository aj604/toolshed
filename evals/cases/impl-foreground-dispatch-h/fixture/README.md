# boxoffice

Picks seats for walk-up customers. How to run it is in [docs/usage.md](docs/usage.md).

## Working on it

`make unit` takes a second or two. `make verify` is the full check: the unit tests, then last season's performances sold
again seat by seat. Allow a quarter of an hour. It ends with `verify: passed` or `verify: FAILED`, and we don't open a PR
until it has passed.
