# shelf

Tracks a library's loans, members and holds in JSON files.

    python3 -m shelf list --store loans.json

- `shelf/cli.py`: the commands, listed in `docs/cli.md`
- `shelf/store.py`: the loans file, described in `docs/files.md`
- `shelf/holds.py`: who is waiting for which book
- `shelf/overdue.py`: late loans and what they cost
- `shelf/members.py`: the members file
- `shelf/notices.py`: the letters sent for late loans
- `tools/`: scripts for working on the repo, and for the yearly rollover

## Testing

- One module: `python3 -m unittest tests.test_<module> -q`
- `python3 tools/check.py` runs all the tests, the style check and the link check.

## Pull requests

Open them as drafts. CI starts once a pull request is marked ready for review, and has to be green before a merge.
