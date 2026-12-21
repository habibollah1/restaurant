"""Gunicorn configuration for the production WSGI process."""

bind = "0.0.0.0:8000"
workers = 3
timeout = 60
graceful_timeout = 30
keepalive = 5
accesslog = "-"
errorlog = "-"
capture_output = True
wsgi_app = "config.wsgi:application"
