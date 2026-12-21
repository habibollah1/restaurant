import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


BASE_DIR = Path(__file__).resolve().parents[2]


PRODUCTION_PROBE_ENV = {
    "DJANGO_ENV": "production",
    "DJANGO_DEBUG": "False",
    "DJANGO_ALLOWED_HOSTS": "parsian.example",
    "DJANGO_HEALTHCHECK_HOST": "parsian.example",
    "FRONTEND_BASE_URL": "https://parsian.example",
    "PUBLIC_BACKEND_URL": "https://api.parsian.example",
    "DJANGO_SECRET_KEY": "production-settings-test-key-" + ("x" * 40),
    "ZARINPAL_SANDBOX": "false",
    "ZARINPAL_MERCHANT_ID": "prod-merchant-test",
    "DJANGO_CSRF_TRUSTED_ORIGINS": "https://parsian.example",
    "DJANGO_CORS_ALLOWED_ORIGINS": "https://parsian.example",
    "DJANGO_SECURE_PROXY_SSL_HEADER": "HTTP_X_FORWARDED_PROTO,https",
    "DJANGO_NUM_PROXIES": "1",
    "DJANGO_EMAIL_HOST": "smtp.example",
    "DJANGO_EMAIL_HOST_USER": "noreply",
    "DJANGO_EMAIL_HOST_PASSWORD": "not-a-real-password",
    "DJANGO_DEFAULT_FROM_EMAIL": "noreply@parsian.example",
    "DJANGO_SECURE_SSL_REDIRECT": "False",
    "DJANGO_SESSION_COOKIE_SECURE": "False",
    "DJANGO_CSRF_COOKIE_SECURE": "False",
    "DJANGO_SECURE_HSTS_SECONDS": "0",
}


def _run_settings_probe(extra_env, script_body, *, unset=()):
    env = os.environ.copy()
    env.update(extra_env)
    for name in unset:
        env.pop(name, None)
    env["DJANGO_SETTINGS_MODULE"] = "config.settings"
    script = (
        "import django\n"
        "django.setup()\n"
        "from django.conf import settings\n"
        "from django.http.request import validate_host\n"
        + script_body
    )
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=os.getcwd(),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class ProductionHealthcheckSettingsTests(SimpleTestCase):
    def test_production_does_not_append_localhost_and_keeps_public_host(self):
        result = _run_settings_probe(
            PRODUCTION_PROBE_ENV,
            "print('HOSTS=' + ','.join(settings.ALLOWED_HOSTS))\n"
            "print('CHECK=' + settings.DJANGO_HEALTHCHECK_HOST)\n"
            "print('PUBLIC=' + str(validate_host('parsian.example', settings.ALLOWED_HOSTS)))\n"
            "print('LOCAL=' + str(validate_host('localhost', settings.ALLOWED_HOSTS)))\n"
            "print('EVIL=' + str(validate_host('evil.example', settings.ALLOWED_HOSTS)))\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("HOSTS=parsian.example", result.stdout)
        self.assertNotIn("localhost", result.stdout)
        self.assertIn("CHECK=parsian.example", result.stdout)
        self.assertIn("PUBLIC=True", result.stdout)
        self.assertIn("LOCAL=False", result.stdout)
        self.assertIn("EVIL=False", result.stdout)
        self.assertNotIn("*", result.stdout)

    def test_production_rejects_missing_healthcheck_host(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra.pop("DJANGO_HEALTHCHECK_HOST")
        result = _run_settings_probe(
            extra,
            "print('loaded')\n",
            unset=("DJANGO_HEALTHCHECK_HOST",),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_HEALTHCHECK_HOST", result.stderr)
        self.assertNotIn("loaded", result.stdout)

    def test_production_rejects_empty_healthcheck_host(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_HEALTHCHECK_HOST"] = ""
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_HEALTHCHECK_HOST", result.stderr)
        self.assertNotIn("loaded", result.stdout)

    def test_production_rejects_healthcheck_host_outside_allowed_hosts(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_HEALTHCHECK_HOST"] = "evil.example"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_HEALTHCHECK_HOST", result.stderr)
        self.assertNotIn("loaded", result.stdout)

    def test_development_does_not_require_healthcheck_host(self):
        result = _run_settings_probe(
            {
                "DJANGO_ENV": "development",
                "DJANGO_DEBUG": "True",
                "DJANGO_ALLOWED_HOSTS": "parsian.example",
            },
            "print('HOSTS=' + ','.join(settings.ALLOWED_HOSTS))\n"
            "print('DEBUG=' + str(settings.DEBUG))\n",
            unset=("DJANGO_HEALTHCHECK_HOST",),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("HOSTS=parsian.example", result.stdout)
        self.assertIn("DEBUG=True", result.stdout)
        self.assertNotIn("localhost", result.stdout)

    def test_production_compose_healthchecks_use_configured_host(self):
        compose = (BASE_DIR / "docker-compose.prod.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("/foods/", compose)
        self.assertIn("DJANGO_HEALTHCHECK_HOST", compose)
        self.assertIn("headers={'Host': host}", compose)
        self.assertIn('--header=\\"Host: $$DJANGO_HEALTHCHECK_HOST\\"', compose)
        self.assertIn("http://127.0.0.1:8000/foods/", compose)
        self.assertIn("http://127.0.0.1/foods/", compose)
        self.assertIn("${DJANGO_HEALTHCHECK_HOST:?", compose)
        self.assertNotIn("Host': 'localhost'", compose)
        self.assertNotIn("Host: localhost", compose)
        self.assertNotIn("ALLOWED_HOSTS = ['*']", compose)

    def test_production_compose_web_and_nginx_share_required_healthcheck_host(self):
        compose = (BASE_DIR / "docker-compose.prod.yml").read_text(
            encoding="utf-8"
        )
        required = (
            "DJANGO_HEALTHCHECK_HOST: "
            "${DJANGO_HEALTHCHECK_HOST:?DJANGO_HEALTHCHECK_HOST is required and must not be empty}"
        )
        self.assertEqual(compose.count(required), 3)
        self.assertNotIn(
            "DJANGO_HEALTHCHECK_HOST: ${DJANGO_HEALTHCHECK_HOST}\n",
            compose,
        )
        web_block = compose.split("\n  db:", 1)[0]
        nginx_block = compose.split("\n  nginx:", 1)[1]
        self.assertIn(required, web_block)
        self.assertIn(required, nginx_block)
        base_compose = (BASE_DIR / "docker-compose.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("env_file:", base_compose)
        self.assertNotIn("DJANGO_HEALTHCHECK_HOST", base_compose)
