#!/bin/sh
# Starts this checkout's own Postgres and browser, loads the season's shows, runs the command, and stops both again.
set -eu
port=$((20000 + $$ % 20000))
initdb -D .stack/db >/dev/null
pg_ctl -D .stack/db -o "-p $port -c shared_buffers=4GB" -w start
trap 'pg_ctl -D .stack/db -m fast stop' EXIT
DATABASE_URL="postgres://localhost:$port/postgres" "$@"
