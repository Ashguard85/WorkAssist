#!/bin/sh
# Restores into a NEW disposable database only. Never writes to the live database.
set -eu
[ "$#" -eq 1 ] && [ -s "$1" ] || { echo 'Verwendung: deployment/restore-check.sh backup.dump' >&2; exit 2; }
docker compose exec -T db sh -ceu '
  target="wa_restorecheck_$(date +%s)_$$"
  [ "$target" != "$POSTGRES_DB" ] || exit 1
  createdb -U "$POSTGRES_USER" "$target"
  trap '\''dropdb -U "$POSTGRES_USER" "$target"'\'' EXIT
  pg_restore --exit-on-error --no-owner --no-privileges -U "$POSTGRES_USER" -d "$target"
  psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$target" -c "SELECT (SELECT count(*) FROM users) AS users, (SELECT count(*) FROM instructions) AS instructions, (SELECT count(*) FROM versions) AS versions, (SELECT count(*) FROM media_assets) AS media_assets;"
  invalid=$(psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$target" -At -c "SELECT count(*) FROM instructions i LEFT JOIN versions v ON v.id=i.published WHERE i.published IS NOT NULL AND (v.id IS NULL OR v.instruction_id<>i.id OR v.state<> '\''published'\'');")
  [ "$invalid" = 0 ] || { echo "Ungültige Publikationsverweise: $invalid" >&2; exit 1; }
  echo "Restore-Test abgeschlossen (separate Datenbank $target)."
' < "$1"
