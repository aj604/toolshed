# refunddesk

Refunds that need a person. Shops call the intake, a screener looks at each call and writes a note, and a clerk decides.
The desk holds three refunds at a time, so a clerk isn't shown a hundred at once. The rest are parked until a place is
free.

Each day has its own folder with `events.jsonl` (what happened, only ever added to) and `desk.json` (what is open now).
`docs/events.md` describes both, and `docs/shops.md` is what we give the shops. `samples/` has a recorded day.

## Commands

    python3 -m refunddesk --day samples/tuesday list          # open refunds: at the desk, then parked
    python3 -m refunddesk --day samples/tuesday show R-35     # one refund, with the screener's note
    python3 -m refunddesk --day FOLDER resolve R-35 approve --clerk kim

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
