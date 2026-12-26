# drip

Controller for a small irrigation rig. `drip/controller.py` runs a watering plan and writes a log; the other commands read logs.

    python3 -m drip run plan.json --log run.jsonl
    python3 -m drip summary run.jsonl
    python3 -m drip requests run.jsonl

The plan and the log are described in `docs/`. A log can be read while its run is still going.

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
