# refunddesk

Refunds that need a person. Shops call the intake, a screener looks at each call and writes a note, and a clerk decides.
The desk holds three refunds at a time, so a clerk isn't shown a hundred at once. The rest are parked until a place is
free.

Each day has its own folder with `events.jsonl` (what happened, only ever added to) and `desk.json` (what is open now).
`docs/events.md` describes both, and `docs/shops.md` is what we give the shops. `samples/` has a recorded day.

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
