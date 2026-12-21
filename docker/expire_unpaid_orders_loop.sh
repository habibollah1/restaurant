#!/bin/sh
set -eu

INTERVAL="${EXPIRE_UNPAID_ORDERS_INTERVAL_SECONDS:-300}"

echo "expire_unpaid_orders scheduler started interval=${INTERVAL}s"

while true; do
    if python manage.py expire_unpaid_orders; then
        echo "expire_unpaid_orders run succeeded"
    else
        echo "expire_unpaid_orders run failed" >&2
    fi
    sleep "$INTERVAL"
done
