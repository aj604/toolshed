# The state folder

`haul --state DIR` keeps everything it knows in one folder.

| Path | Holds |
|---|---|
| `queue.jsonl` | Every job event, oldest first |
| `spool/` | One `.part` file per unfinished copy |
| `reports/` | One JSON file per run |
| `haul.json` | [Settings](../README.md#settings) |
| `run.lock` | Held while a run is going |

Deleting the folder forgets every job. It never touches sources or targets.
