# Commands

Every command takes `--store <file>`, the loans file.

| Command | What it does |
|---|---|
| `shelf list` | Prints each loan as `<due>  <member>  <isbn>`, soonest due first |
| `shelf return --member M --isbn I` | Removes one loan. Exits 2 if there is no such loan |
