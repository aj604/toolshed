# Routing

`routing` has four tables. `routes` and `channels` hold one entry per name; `feeds` and `dynamic_channels` are single tables.

| Key | routes | channels | feeds | dynamic_channels |
|---|---|---|---|---|
| `from`, `to` | required | | | |
| `writers` | | required | | required |
| `publishers` | | | required | |
| `readers` | | required | required | required |
| `team_scoped` | | false | false | false |
| `delivery` | `push_and_pull` | `push_and_pull` | `pull` | `push_and_pull` |
| `max_message_bytes` | 65536 | 65536 | 65536 | 65536 |
| `max_retained_entries` | | | 1000 | 200 |
| `max_channels` | | | | 64 |

A cell with a value is an optional key and its default. An empty cell means the key isn't allowed there.

- `writers`, `publishers` and `readers` are `"all"` or a list of agent names.
- `delivery` is `push`, `pull` or `push_and_pull`. With `push`, readers can't pull; with `pull`, nothing is pushed.
- With `team_scoped`, a message only reaches readers on its author's team, whether pushed or pulled. `max_channels` is then
  counted per team rather than for the whole run.
- The author of a channel message always gets it back. The author of a feed entry gets it only when it is also a reader.
- A default is never written to the file. Absent stays absent, because defaults differ by kind and may change.
