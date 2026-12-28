# Production setup

This document describes the environment variables and runtime layout used by
the Parsian restaurant backend. Names and requirements come from the current
code in `config/settings.py`, `docker-compose.yml`, `docker-compose.prod.yml`,
`gunicorn.conf.py`, `docker/entrypoint.sh`, and `nginx/`.

Copy `.env.example` to a private `.env`. Do not commit `.env`. Do not put real
secrets in `.env.example` or in this document.

Django reads the prefixed names below. Unprefixed names such as `SECRET_KEY`,
`ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` are not
loaded by `config/settings.py`.

## Development and Production

| Item | Development | Production |
| --- | --- | --- |
| Compose files | `docker-compose.yml` | `docker-compose.yml` + `docker-compose.prod.yml` |
| Process | `runserver` on host port 8000 | Gunicorn behind Nginx; SPA built by `frontend` and served by Nginx |
| Unpaid-order expiry | not scheduled | `expire-orders` service every 5 minutes |
| `DJANGO_ENV` | `development` | `production` |
| `DJANGO_DEBUG` | `True` | forced `False` when `DJANGO_ENV=production` |
| Database port | `127.0.0.1:3307` | unpublished |
| Email | console backend by default; `DJANGO_EMAIL_ENABLED` defaults to `True` | SMTP required when `DJANGO_EMAIL_ENABLED` is `True` (the default). Dummy backend when `False`. |
| Zarinpal | sandbox may stay `true`; `DJANGO_ONLINE_PAYMENT_ENABLED` defaults to `True` | `ZARINPAL_SANDBOX` must be explicitly `false`. Merchant ID required when `DJANGO_ONLINE_PAYMENT_ENABLED` is `True` (the default). |
| CORS / CSRF / callback URLs | localhost HTTP is allowed | Match TLS mode: HTTP origins while SSL redirect is off; HTTPS required after TLS is enabled |
| Swagger `/api/docs/` and `/api/schema/` | public | staff only |
| HTTPS redirect, Secure cookies, HSTS | off | off until certificates exist; then enable together |

`DJANGO_ENV=production` forces `DEBUG=False` even if `DJANGO_DEBUG=True`.
When `DEBUG` is False, `config/settings.py` refuses to start unless the
fail-closed checks pass.

## Required Production settings

These checks run when `DEBUG` is False.

### Application identity

| Variable | Role |
| --- | --- |
| `DJANGO_ENV` | Must be `development` or `production`. Production overlay sets `production`. |
| `DJANGO_DEBUG` | Development debug flag. Ignored as True in production because `DJANGO_ENV=production` forces debug off. Default is False. |
| `DJANGO_SECRET_KEY` | Required. Production rejects empty values, values shorter than 50 characters, `django-insecure-` prefixes, `replace-with-` prefixes, and the literals `changeme`, `secret`, and `password`. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames. Required and non-empty when debug is off. Include the public API host. Production does not add `localhost` automatically. |
| `DJANGO_HEALTHCHECK_HOST` | Host header used by Production Compose healthchecks. Required when debug is off. Must match one `DJANGO_ALLOWED_HOSTS` entry, typically the public API host. Production Compose requires the variable with `${DJANGO_HEALTHCHECK_HOST:?...}` and injects the same interpolated value into Web and Nginx. Missing or empty values fail Compose processing. Django still rejects an unmatched host when debug is off. |

### Database

| Variable | Role |
| --- | --- |
| `DJANGO_DATABASE_ENGINE` | Django database engine. Default `django.db.backends.mysql`. |
| `DJANGO_DATABASE_NAME` | Database name. Required. |
| `DJANGO_DATABASE_USER` | Database user. Required. |
| `DJANGO_DATABASE_PASSWORD` | Database password. Required. |
| `DJANGO_DATABASE_HOST` | Database host. Default `db`. |
| `DJANGO_DATABASE_PORT` | Database port. Default `3306`. |
| `DJANGO_DATABASE_ROOT_PASSWORD` | Used by Compose for MySQL root. Not read by Django settings. |

### Public URLs, CORS, and CSRF

| Variable | Role |
| --- | --- |
| `FRONTEND_BASE_URL` | Browser origin used after the Zarinpal callback. Required when debug is off. Origin only (no path, query, fragment, or userinfo). Must be HTTPS when `DJANGO_SECURE_SSL_REDIRECT` is True; HTTP is allowed while TLS redirect stays off. |
| `PUBLIC_BACKEND_URL` | Public API origin used to build the Zarinpal callback URL. Same scheme rules as `FRONTEND_BASE_URL`. |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Comma-separated browser origins allowed to call the API. Required when debug is off and must not contain `*`. Scheme must match TLS mode. Credentials stay disabled. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins trusted for CSRF, including admin login. Required when debug is off. Scheme must match TLS mode. |

### HTTPS and proxy

Production Nginx always publishes ports 80 and 443. Port 80 serves the API and
ACME challenges. Port 443 is enabled automatically when
`nginx/certs/fullchain.pem` and `nginx/certs/privkey.pem` are present
(`nginx/entrypoint.sh` copies `https.conf.template`). Keep redirect, Secure
cookies, and HSTS off until those certificates exist and public URLs use
`https://`.

| Variable | Role |
| --- | --- |
| `DJANGO_SECURE_SSL_REDIRECT` | Default False. If True, Production also requires Secure cookies and positive HSTS. |
| `DJANGO_SESSION_COOKIE_SECURE` | Default False. Production currently requires this to stay False while SSL redirect is off. |
| `DJANGO_CSRF_COOKIE_SECURE` | Default False. Same rule as the session cookie. |
| `DJANGO_SECURE_HSTS_SECONDS` | Default 0. Production currently requires 0 while SSL redirect is off. If preload is enabled, the value must be at least 31536000 and include-subdomains must be True. |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | Default False. |
| `DJANGO_SECURE_HSTS_PRELOAD` | Default False. |
| `DJANGO_SECURE_CONTENT_TYPE_NOSNIFF` | Default True. Production refuses to start if this is disabled. |
| `DJANGO_SECURE_REFERRER_POLICY` | Default `same-origin`. Production requires a non-empty value. |
| `DJANGO_SECURE_PROXY_SSL_HEADER` | Required when debug is off. Production overlay sets `HTTP_X_FORWARDED_PROTO,https`. |
| `DJANGO_USE_X_FORWARDED_HOST` | Default False. Production overlay sets True because Nginx overwrites `X-Forwarded-Host`. |
| `DJANGO_USE_X_FORWARDED_PORT` | Default False. |
| `DJANGO_NUM_PROXIES` | Default 0. Production requires at least 1. Overlay sets 1. |
| `GUNICORN_FORWARDED_ALLOW_IPS` | Gunicorn forwarded IP allowlist. Default `127.0.0.1`. Overlay sets `*`. |
| `COLLECT_STATIC` | Entrypoint collects static files when this is `1`. Overlay sets `1`. |

Session cookies are HttpOnly. CSRF cookies are not HttpOnly. Both use
`SameSite=Lax`. `X_FRAME_OPTIONS` is `DENY`.

### SMTP

Development uses the console email backend unless `DJANGO_EMAIL_BACKEND` is
set. `DJANGO_EMAIL_ENABLED` defaults to `True` when omitted.

When `DJANGO_EMAIL_ENABLED=True`, Production requires the SMTP backend and
credentials.

When `DJANGO_EMAIL_ENABLED=False`, real SMTP is not required. The backend uses
Django's dummy email backend, which discards messages and does not write them
to logs. `POST /auth/users/reset_password/` and
`POST /auth/users/reset_username/` return a generic HTTP 503 response and do
not reveal whether an account exists. Registration, login, and order creation
do not depend on email being enabled.

To re-enable email, set `DJANGO_EMAIL_ENABLED=True` and provide valid SMTP
settings, then restart the services that load `.env`.

| Variable | Role |
| --- | --- |
| `DJANGO_EMAIL_ENABLED` | Default True. When False, outbound email is disabled and Production does not require SMTP credentials. |
| `DJANGO_EMAIL_BACKEND` | Development default: console. Production default: SMTP when email is enabled. Production refuses any other backend while email is enabled. When email is disabled, Production requires the dummy backend. |
| `DJANGO_EMAIL_HOST` | SMTP host. Required when debug is off and email is enabled. |
| `DJANGO_EMAIL_PORT` | Default 587. |
| `DJANGO_EMAIL_HOST_USER` | SMTP username. Required when debug is off and email is enabled. |
| `DJANGO_EMAIL_HOST_PASSWORD` | SMTP password. Required when debug is off and email is enabled. Keep it only in private `.env`. |
| `DJANGO_EMAIL_USE_TLS` | Default True. |
| `DJANGO_EMAIL_USE_SSL` | Default False. TLS and SSL cannot both be True. |
| `DJANGO_EMAIL_TIMEOUT` | Default 10 seconds. |
| `DJANGO_DEFAULT_FROM_EMAIL` | From address. Development default `webmaster@localhost`. Required when debug is off and email is enabled. |

Password reset does not reveal whether an email exists. If SMTP send fails,
Production returns a generic server error and does not include mail details.

### Zarinpal

`DJANGO_ONLINE_PAYMENT_ENABLED` defaults to `True` when omitted.

When `DJANGO_ONLINE_PAYMENT_ENABLED=True`, Production requires a valid
merchant ID.

When `DJANGO_ONLINE_PAYMENT_ENABLED=False`, `POST /payments/start/` returns
HTTP 503 and no new Payment is created. Order creation still works. A newly
created order stays `UNPAID` until a later successful payment. The payment
callback does not verify or settle a payment while online payment is disabled.

`ZARINPAL_SANDBOX` must still be present and `false` in Production, including
when online payment is disabled.

To re-enable online payment, set `DJANGO_ONLINE_PAYMENT_ENABLED=True` and
provide a valid `ZARINPAL_MERCHANT_ID`, then restart the services that load
`.env`.

| Variable | Role |
| --- | --- |
| `DJANGO_ONLINE_PAYMENT_ENABLED` | Default True. When False, starting or verifying online payment is refused. |
| `ZARINPAL_MERCHANT_ID` | Merchant identifier. May be empty in development. Required when debug is off and online payment is enabled. |
| `ZARINPAL_SANDBOX` | Default True. Development may keep sandbox enabled. Production refuses to start unless this variable is present and False. |

Sandbox talks to `sandbox.zarinpal.com`. Live mode talks to
`payment.zarinpal.com`. Payment amount is taken from the stored order/payment
row. Callback `Status` is only a hint; settlement happens after gateway verify.

No real payment should be executed as part of documentation or local checks.

Disabling email or online payment does not relax other Production fail-closed
checks. `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, CSRF, CORS, HTTPS and
proxy settings, and `ZARINPAL_SANDBOX=false` remain required.

### Throttling

These optional rate variables have code defaults:

- `THROTTLE_ANON_RATE`
- `THROTTLE_USER_RATE`
- `THROTTLE_REGISTER_RATE`
- `THROTTLE_LOGIN_RATE`
- `THROTTLE_PASSWORD_RESET_RATE`
- `THROTTLE_ACTIVATION_RATE`
- `THROTTLE_TOKEN_REFRESH_RATE`
- `THROTTLE_TOKEN_VERIFY_RATE`
- `THROTTLE_TOKEN_BLACKLIST_RATE`
- `THROTTLE_SET_PASSWORD_RATE`
- `THROTTLE_USERNAME_RESET_RATE`
- `THROTTLE_APPLY_COUPON_RATE`

`COUPON_RESERVATION_TTL_MINUTES` defaults to 30 and must be a positive integer.

## Unpaid order expiry

Production starts a dedicated `expire-orders` service from
`docker-compose.prod.yml`. Development Compose does not start this service, so
local `runserver` does not cancel orders in the background.

The service runs `python manage.py expire_unpaid_orders` every
`EXPIRE_UNPAID_ORDERS_INTERVAL_SECONDS` seconds. The Production default is
`300` seconds. The command itself uses a MySQL advisory lock, so a second
overlapping run is skipped instead of canceling the same orders twice.

The job considers unpaid orders older than the TTL. Before canceling, it
resolves pending payments. Authority-less pending rows can be marked failed.
Pending rows that already have an Authority are verified with Zarinpal when
online payment is enabled: a successful verify settles the order, a definitive
failure is recorded, and an unknown outcome leaves the order unpaid and skips
cancel.

When `DJANGO_ONLINE_PAYMENT_ENABLED=False`, the job does not send a verify
request to Zarinpal. An unpaid order with no Payment can still be canceled
after the TTL. An existing pending Payment with an Authority is left pending,
the order stays `UNPAID`, and cancel is skipped because the gateway outcome is
unknown.

Install and start with the rest of the Production stack:

```text
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

Watch scheduler logs:

```text
docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f expire-orders
```

A successful cycle prints `expire_unpaid_orders run succeeded` and a summary
such as `canceled=0 skipped=0 errors=0`. A failed cycle prints
`expire_unpaid_orders run failed` on stderr and the command error summary.
The loop continues after a failure so a later cycle can retry.

To run one cycle by hand without waiting for the interval:

```text
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec web python manage.py expire_unpaid_orders
```

## Startup order

1. Put Production values in the private `.env`. Do not commit that file.
   Required keys include `DJANGO_HEALTHCHECK_HOST`, `DJANGO_CSRF_TRUSTED_ORIGINS`,
   SMTP when `DJANGO_EMAIL_ENABLED` is `True` (`DJANGO_EMAIL_HOST`, user,
   password, `DJANGO_DEFAULT_FROM_EMAIL`), live Zarinpal settings including
   `ZARINPAL_SANDBOX=false` and a merchant ID when
   `DJANGO_ONLINE_PAYMENT_ENABLED` is `True`, and matching public URL/CORS
   origins. For a temporary initial deployment, email or online payment may be
   disabled as described above. See the checklist at the end of `.env.example`.
2. Confirm the MySQL named volume is the intended data volume. Compose creates
   it on first start when missing. Do not delete or recreate volumes as part of
   a normal start.
3. Start the Production stack with both Compose files so Gunicorn becomes
   healthy before Nginx starts:

```text
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

4. Compose starts `db`, then `web`. The Production web service runs
   `gunicorn --config /code/gunicorn.conf.py`. The entrypoint runs
   `migrate --noinput` when `RUN_MIGRATIONS=1` (Production web default), then
   collects static files when `COLLECT_STATIC=1`. The `expire-orders` worker
   sets `RUN_MIGRATIONS=0` so it does not race schema updates.
5. After `web` is healthy, Compose builds/runs the one-shot `frontend`
   service (Vite production build into the `frontend_dist` volume), then
   starts `expire-orders` and Nginx. `expire-orders` is Production-only and
   is not published on a host port. Web and Nginx healthchecks request
   `/foods/` and send `Host: $DJANGO_HEALTHCHECK_HOST`. Both services receive
   that value from the same required Compose interpolation. The host must
   already be listed in `DJANGO_ALLOWED_HOSTS`. A missing, empty, or
   unmatched host fails Production startup instead of reporting a healthy
   service.
6. Nginx publishes ports 80 and 443, proxies API paths to `web:8000`, serves
   the SPA from `frontend_dist`, serves `/static/` and `/media/`, overwrites
   forwarded headers, and applies request limits. Payment result paths such
   as `/payment/success` are SPA routes. TLS on 443 activates only when
   certificate files are mounted.
7. Gunicorn is not published on a host port in the Production overlay.
   Leave `VITE_API_BASE_URL` empty so the SPA calls the same origin through
   Nginx. Set it only when the SPA is hosted on a different origin.

## HTTPS later

Do this only after a real domain and certificate exist:

1. Place `fullchain.pem` and `privkey.pem` under `nginx/certs/`.
2. Restart Nginx so `entrypoint.sh` loads `https.conf.template` on port 443.
3. Point `FRONTEND_BASE_URL`, `PUBLIC_BACKEND_URL`, CORS origins, CSRF origins,
   and `DJANGO_ALLOWED_HOSTS` at the real HTTPS names.
4. Set `DJANGO_SECURE_SSL_REDIRECT=True`, both Secure cookie flags to True, and
   a positive `DJANGO_SECURE_HSTS_SECONDS`. Django then rejects HTTP origins.
5. Keep `DJANGO_SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https`.
6. Restart only the services that must reload config. Do not delete volumes.

Until that happens, Production may use matching `http://` origins while SSL
redirect stays off. Live Zarinpal callbacks need a reachable HTTPS
`PUBLIC_BACKEND_URL`, so enable TLS before taking real payments.

## Cache and throttles

DRF throttles use Django's database cache so counters are shared across the
three Gunicorn workers:

```text
django.core.cache.backends.db.DatabaseCache
LOCATION=parsian_cache
```

`docker/entrypoint.sh` runs `migrate` then `createcachetable` before the app
starts. Nginx request limits still apply in front of Gunicorn. Redis is not
part of the current architecture and should not be added without an explicit
decision.

## What has not been tested live

The following have not been executed as real Production operations:

- A public deploy
- Real HTTPS with a domain and certificate
- A real Zarinpal payment
- Real SMTP delivery to a user mailbox
- The commented HTTPS Nginx example as a live listener

Local checks can validate settings, unit tests, and Compose file structure.
They do not replace those live Production tests.
