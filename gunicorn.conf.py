"""Gunicorn configuration for the production WSGI process."""

import os

bind = "0.0.0.0:8000"
forwarded_allow_ips = os.getenv("GUNICORN_FORWARDED_ALLOW_IPS", "127.0.0.1")
workers = 3
timeout = 60
graceful_timeout = 30
keepalive = 5
accesslog = "-"
errorlog = "-"
capture_output = True
wsgi_app = "config.wsgi:application"
