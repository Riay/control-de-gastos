#!/bin/sh
# Aplica migraciones antes de arrancar. Si fallan, el contenedor no arranca (y la versión anterior sigue sirviendo).
set -e
python manage.py migrate --noinput
exec "$@"
