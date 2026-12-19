#!/usr/bin/env bash
# Start a private PostgreSQL server, run one command, stop the server.
# Usage: with_postgres.sh DATA_DIR COMMAND [ARGS...]
# Needs initdb, pg_ctl, createdb and psql on PATH (the Makefile gets them from nix).
# The command receives Q1_DATABASE_URL_BASE; the database names are xtrackr_q1_otto and xtrackr_q1_retailrocket.
set -euo pipefail
PGDIR=$1
shift
mkdir -p "$(dirname "$PGDIR")"
if [ ! -f "$PGDIR/PG_VERSION" ]; then
  initdb -D "$PGDIR" -U xtrackr --auth=trust --encoding=UTF8 --locale=C >/dev/null
fi
# A leftover server from an interrupted run would hold the data directory.
pg_ctl -D "$PGDIR" -m immediate stop >/dev/null 2>&1 || true
PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
# fsync is off because this database is thrown away. It changes speed, not results.
pg_ctl -D "$PGDIR" -l "$PGDIR/server.log" -w -t 120 start -o "-p $PORT -c listen_addresses=127.0.0.1 -c unix_socket_directories='' -c fsync=off -c synchronous_commit=off -c full_page_writes=off -c shared_buffers=256MB -c max_connections=100 -c max_wal_size=4GB" >/dev/null
trap 'pg_ctl -D "$PGDIR" -m fast stop >/dev/null 2>&1 || true' EXIT
# One database per dataset, so the two datasets can run side by side.
for name in otto retailrocket; do
  createdb -h 127.0.0.1 -p "$PORT" -U xtrackr "xtrackr_q1_$name" 2>/dev/null || true
done
export Q1_DATABASE_URL_BASE="postgres://xtrackr@127.0.0.1:$PORT/"
export Q1_POSTGRES_VERSION="$(postgres --version)"
"$@"
