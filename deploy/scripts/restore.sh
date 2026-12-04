#!/bin/sh
# Restaura un respaldo de la carpeta backups/. Uso (en deploy/): ./scripts/restore.sh backups/finanzas-AAAAMMDD-HHMM.sql.gz
set -eu
[ -f "${1:-}" ] || { echo "Uso: $0 <archivo.sql.gz>"; exit 1; }
echo "Esto reemplaza TODOS los datos actuales con $1. Escribe 'si' para continuar:"
read -r ok; [ "$ok" = "si" ] || exit 1
docker compose stop api
docker compose exec -T backup sh -c "gunzip -c /backups/$(basename "$1") | psql -v ON_ERROR_STOP=1 -q"
docker compose start api
echo "Restaurado."
