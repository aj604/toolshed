# Files

The loans file is a JSON object with one key, `loans`: a list of objects with `member`, `isbn` and `due`
(`YYYY-MM-DD`), sorted by due date. A file that doesn't exist yet counts as empty. The commands that change it are in
[cli.md](cli.md).
