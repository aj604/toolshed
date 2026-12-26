# The day folder

## `events.jsonl`

One event per line, in the order things happened. Every event has `seq` (its line number, from 0), `at` (unix seconds) and
`type`.

| Type | When | Other fields |
|---|---|---|
| `screened` | The screener has looked at a shop's call | `ref`, `amount`, `note`, `by` |
| `queued` | A refund gets a place at the desk | `id`, `ref`, and `screened`, the `seq` of its `screened` event. A refund that was parked first has `parked: true` instead |
| `resolved` | A clerk decided | `id`, `outcome`, `clerk` |

`by` is `screener` when the refund could go straight to the desk, and `overflow` when the desk was full and the refund was
parked. The note is the screener's either way.

The office's export reads these files every night, so their format is fixed.

## `desk.json`

    {"next": 8, "queue": [...], "parked": [...]}

Both lists hold refunds as `{"id", "ref", "amount", "since"}`, oldest first. `since` is when
the shop called.
