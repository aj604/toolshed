# Box office

Sells seats for a theatre. Go, standard library, Postgres.

- `make test` is the whole suite: unit tests, then the browser tests against a database with a season of shows. Run it before you open or approve a pull request.
- Money is in cents. A *hold* keeps a seat for a buyer who hasn't paid yet.
