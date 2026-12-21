#!/bin/sh
set -eu

TEMPLATE=/etc/nginx/https.conf.template
TARGET=/etc/nginx/conf.d/https.conf
CERT=/etc/nginx/certs/fullchain.pem
KEY=/etc/nginx/certs/privkey.pem

# Enable TLS only when both certificate files are present. Port 80 stays up
# for ACME and healthchecks whether or not HTTPS is active.
if [ -f "$TEMPLATE" ] && [ -f "$CERT" ] && [ -f "$KEY" ]; then
    cp "$TEMPLATE" "$TARGET"
else
    rm -f "$TARGET"
fi

exec /docker-entrypoint.sh nginx -g "daemon off;"
