# almanac

Keeps local copies of published feeds, each pinned to a checksum, and builds a page from every one.

    almanac run FEEDS CACHE [--once]
    almanac pin FILE

`FEEDS` has one feed per line: its name, its pin and the path of its source, usually on a network mount. `run` refreshes
the cache, builds the pages, records the round, then waits five minutes. `--once` stops after one round. `pin` prints a
file's checksum.

## Cache

One file per feed, named after the feed. `refresh` copies each source into it. `read` checks the file against the feed's
pin and refuses it as `feed missing` or `feed corrupt`.

## Rounds

`CACHE/.rounds` has one file per finished round. The first record of a round wins, so two workers can share a cache.

## Testing

`cargo test` runs everything in a few seconds. It must pass before a PR.
