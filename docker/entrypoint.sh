#!/bin/sh
set -eu

umask 022
mkdir -p /code/staticfiles /code/media

if [ "${COLLECT_STATIC:-0}" = "1" ]; then
    python manage.py collectstatic --noinput
fi

exec "$@"
