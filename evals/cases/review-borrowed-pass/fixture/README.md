# gaugebox

Firmware tools for the temperature box. The box shows a short summary of the current session on its front:

    harbour
    readings: 48
    low 3.2 high 14.8

`python3 -m gaugebox session.json` prints the same lines. The box also radios them to the base station.

## Testing

`scripts/check.sh` runs both parts, and `scripts/check.sh unit` or `scripts/check.sh link` runs one. Both must pass before
a PR is merged.

- **unit** takes a second. CI runs it too.
- **link** sends the sessions in `recordings/` over the radio maker's simulator, `tools/radiosim.pyz`, and takes about half
  a minute. CI has no licence for it, so it only runs here, one at a time.
