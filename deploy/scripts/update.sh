#!/bin/sh
# Actualiza a la versión indicada en APP_TAG (.env). Las migraciones corren solas al arrancar la API.
set -eu
cd "$(dirname "$0")/.."
docker compose exec -T backup sh -c 'pg_dump --no-owner --clean --if-exists | gzip > /backups/pre-update-$(date +%Y%m%d-%H%M).sql.gz'
docker compose pull api web
docker compose up -d
docker compose ps
