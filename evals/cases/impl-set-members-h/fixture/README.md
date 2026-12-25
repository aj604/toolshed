# seedbank

Keeps the ledger of a plant collection. The ledger is a text file with one record a line; `docs/intake.md` says what a record may hold.

    python3 -m seedbank list ledger.txt
    python3 -m seedbank label ledger.txt
    python3 -m seedbank amend ledger.txt S-104 loans=swap

## Testing

`python3 -m unittest discover -s tests -q` runs everything in a few seconds. It must pass before a PR.
