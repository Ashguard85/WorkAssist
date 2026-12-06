#!/bin/sh
# Run from the existing Compose project directory, with the same -p / COMPOSE_PROJECT_NAME.
set -eu
umask 077
if [ "$#" -ne 1 ]; then echo 'Verwendung: deployment/backup.sh /sicherer/pfad/backup.dump' >&2; exit 2; fi
out=$1
[ ! -e "$out" ] || { echo 'Zieldatei existiert bereits.' >&2; exit 1; }
tmp=$(mktemp "${out}.tmp.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT HUP INT TERM
docker compose exec -T db sh -ceu 'exec pg_dump -Fc --no-owner --no-privileges -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$tmp"
[ -s "$tmp" ] || { echo 'Leere Sicherung.' >&2; exit 1; }
# Validate that the archive header/catalog can be read before publishing it.
docker compose exec -T db pg_restore --list < "$tmp" >/dev/null
# Link atomically; never overwrite another backup.
ln "$tmp" "$out"
echo "Sicherung erstellt: $out"
