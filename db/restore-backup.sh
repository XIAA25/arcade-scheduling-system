#!/bin/sh
# Replaces everything in the database with a backup made in the dashboard (Settings, "Backup").
# Runs inside the db container; the steps around it are in README.md, under "Backup".
#
# All or nothing: the file is read completely first, and the replacing is one transaction. Whatever goes wrong,
# the database stays as it was.
set -eu

backup="${1:?Usage: sh /restore-backup.sh <file>}"

connected=$(psql -U arcade -d arcade -tAc "SELECT count(*) FROM pg_stat_activity
  WHERE datname = 'arcade' AND backend_type = 'client backend' AND pid <> pg_backend_pid()")
if [ "$connected" -ne 0 ]; then
  echo "The backend is still running. Stop it first: docker compose stop orchestrator" >&2
  exit 1
fi

sql=$(mktemp)
trap 'rm -f "$sql"' EXIT
pg_restore --no-owner --file="$sql" "$backup"

# The whole schema goes, so nothing of a newer version is left behind. The new one gets PostgreSQL's own defaults.
psql -q -U arcade -d arcade -v ON_ERROR_STOP=1 -v VERBOSITY=terse --single-transaction \
  -c "SET client_min_messages = warning" \
  -c "DROP SCHEMA public CASCADE" \
  -c "CREATE SCHEMA public AUTHORIZATION pg_database_owner" \
  -c "GRANT USAGE ON SCHEMA public TO PUBLIC" \
  -c "COMMENT ON SCHEMA public IS 'standard public schema'" \
  -f "$sql" > /dev/null
echo "Restored. Start the backend again: docker compose start orchestrator"
