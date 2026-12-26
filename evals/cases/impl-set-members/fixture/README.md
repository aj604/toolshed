# relay

Message relay. The settings file is JSON; `docs/routing.md` describes its `routing` table.

    python3 -m relay routing show --file settings.json
    python3 -m relay routing explain --file settings.json

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
