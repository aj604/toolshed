# kiln

Runs recipes: short lists of shell commands kept in JSON files.

    python3 -m kiln fire recipes/glaze.json
    python3 -m kiln serve recipes/

```json
{
  "title": "Glaze",
  "settings": {"temp": "1240"},
  "hooks": {"before": "./warm-up.sh", "after": "./notify.sh done"},
  "steps": ["./load.sh", "./heat.sh {temp}"]
}
```

`fire` runs the `before` hook, the steps in order, then the `after` hook, in the recipe's folder. It stops at the first
command that fails. What the commands print goes to a log beside the recipe (`glaze.log`).

## The panel

The panel on the workshop wall starts `serve` on a folder of recipes and talks to it over stdin and stdout, one JSON
object per line. A recipe is named by its file name without `.json`.

| Request | Reply |
|---|---|
| `{"do": "list"}` | `{"ok": true, "recipes": [{"name": "glaze", "title": "Glaze"}]}` |
| `{"do": "fire", "recipe": "glaze"}` | `{"ok": true, "code": 0}`, once it has finished |
| `{"do": "log", "recipe": "glaze"}` | `{"ok": true, "text": "..."}` |
| `{"do": "set", "recipe": "glaze", "setting": "temp", "value": "1180"}` | `{"ok": true}` |

A request that can't be met gets `{"ok": false, "error": "..."}`, and the panel shows the error.

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR. Requests are tested
against a running `serve`, with `Panel` from `tests/panel.py`.
