#!/bin/sh
set -eu

umask 022
mkdir -p /code/staticfiles /code/media

# Apply schema changes before serving traffic or running workers.
# Set RUN_MIGRATIONS=0 on one-shot helpers that must not race migrate.
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
    python manage.py migrate --noinput
fi

if [ "${COLLECT_STATIC:-0}" = "1" ]; then
    python manage.py collectstatic --noinput
fi

exec "$@"
