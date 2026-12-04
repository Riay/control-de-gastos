#!/bin/sh
# Restaura un respaldo. Uso (en deploy/): ./scripts/restore.sh backups/finanzas-AAAAMMDD-HHMM.sql.gz
set -eu
[ -f "${1:-}" ] || { echo "Uso: $0 <archivo.sql.gz>"; exit 1; }
echo "Esto reemplaza TODOS los datos actuales con $1. Escribe 'si' para continuar:"
read -r ok; [ "$ok" = "si" ] || exit 1
docker compose stop api
gunzip -c "$1" | docker compose exec -T db psql -U finanzas -d finanzas -v ON_ERROR_STOP=1
docker compose start api
echo "Restaurado."
