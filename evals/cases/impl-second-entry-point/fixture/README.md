# shelf

Keeps a list of the things on a shelf in one JSON file.

    python3 -m shelf --file garage.json list

## Items

| Command | What it does |
|---|---|
| `add TITLE [--tag TAG ...]` | Puts an item on the shelf and prints its id |
| `list [--tag TAG]` | Lists the items |
| `find TEXT` | Lists the items whose title or note has the text |
| `rm ID` | Deletes an item |
| `retag ID TAG ...` | Replaces an item's tags |
| `note ID TEXT` | Sets an item's note |

## Lending

| Command | What it does |
|---|---|
| `lend ID PERSON` | Records who has an item |
| `back ID` | Records that it came back |
| `lent` | Lists what is out, by person |

## The whole shelf

| Command | What it does |
|---|---|
| `limit [N]` | Shows or sets how many items the shelf holds. A full shelf makes room for a new item by letting the oldest go |
| `tidy --before DATE` | Clears out items added before a date |
| `dedupe` | Keeps the oldest item of each title |
| `stats` | Counts items by tag |

## Files

| Command | What it does |
|---|---|
| `export FILE` | Writes the items to another file |
| `import FILE [--replace]` | Adds the items in a file that aren't on the shelf yet. With `--replace`, the shelf ends up the same as the file |
| `sheet FILE` | Writes the shelf as text, one `id \| title \| tags` line per item, to edit by hand |
| `apply FILE` | Makes the shelf match an edited sheet. A line without an id is a new item |

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
