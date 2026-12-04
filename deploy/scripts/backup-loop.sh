#!/bin/sh
# Respaldo diario de PostgreSQL con rotación. Corre dentro del servicio `backup`.
set -eu
while true; do
  f="/backups/finanzas-$(date +%Y%m%d-%H%M).sql.gz"
  if pg_dump --no-owner --clean --if-exists | gzip > "$f.tmp"; then
    mv "$f.tmp" "$f"
    echo "$(date -Iseconds) respaldo ok: $f"
  else
    rm -f "$f.tmp"
    echo "$(date -Iseconds) ERROR en el respaldo" >&2
  fi
  find /backups -name 'finanzas-*.sql.gz' -mtime +"$KEEP_DAYS" -delete
  sleep 86400
done
