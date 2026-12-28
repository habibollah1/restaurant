import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()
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


class ProductionSecuritySettingsTests(SimpleTestCase):
    def test_development_keeps_sandbox_and_console_email(self):
        result = _run_settings_probe(
            {
                "DJANGO_ENV": "development",
                "DJANGO_DEBUG": "True",
                "ZARINPAL_SANDBOX": "true",
            },
            "print('SANDBOX=' + str(settings.ZARINPAL_SANDBOX))\n"
            "print('EMAIL=' + settings.EMAIL_BACKEND)\n"
            "print('SSL=' + str(settings.SECURE_SSL_REDIRECT))\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SANDBOX=True", result.stdout)
        self.assertIn(
            "EMAIL=django.core.mail.backends.console.EmailBackend",
            result.stdout,
        )
        self.assertIn("SSL=False", result.stdout)

    def test_production_accepts_explicit_safe_configuration(self):
        result = _run_settings_probe(
            PRODUCTION_PROBE_ENV,
            "print('DEBUG=' + str(settings.DEBUG))\n"
            "print('SANDBOX=' + str(settings.ZARINPAL_SANDBOX))\n"
            "print('EMAIL=' + settings.EMAIL_BACKEND)\n"
            "print('HSTS=' + str(settings.SECURE_HSTS_SECONDS))\n"
            "print('SSL=' + str(settings.SECURE_SSL_REDIRECT))\n"
            "print('NOSNIFF=' + str(settings.SECURE_CONTENT_TYPE_NOSNIFF))\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DEBUG=False", result.stdout)
        self.assertIn("SANDBOX=False", result.stdout)
        self.assertIn(
            "EMAIL=django.core.mail.backends.smtp.EmailBackend",
            result.stdout,
        )
        self.assertIn("HSTS=0", result.stdout)
        self.assertIn("SSL=False", result.stdout)
        self.assertIn("NOSNIFF=True", result.stdout)
        self.assertNotIn("not-a-real-password", result.stdout)
        self.assertNotIn("not-a-real-password", result.stderr)

    def test_production_rejects_default_or_enabled_sandbox(self):
        missing = dict(PRODUCTION_PROBE_ENV)
        missing.pop("ZARINPAL_SANDBOX")
        result = _run_settings_probe(
            missing,
            "print('loaded')\n",
            unset=("ZARINPAL_SANDBOX",),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ZARINPAL_SANDBOX", result.stderr)

        enabled = dict(PRODUCTION_PROBE_ENV)
        enabled["ZARINPAL_SANDBOX"] = "true"
        result = _run_settings_probe(enabled, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ZARINPAL_SANDBOX", result.stderr)

    def test_production_rejects_https_redirect_without_secure_cookies(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_SECURE_SSL_REDIRECT"] = "True"
        extra["DJANGO_SECURE_HSTS_SECONDS"] = "31536000"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Secure", result.stderr)

    def test_production_rejects_hsts_before_https_is_enabled(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_SECURE_HSTS_SECONDS"] = "31536000"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HSTS", result.stderr)

    def test_production_rejects_missing_smtp_without_leaking_password(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_EMAIL_HOST"] = ""
        extra["DJANGO_EMAIL_HOST_PASSWORD"] = "super-secret-smtp-password"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_EMAIL_HOST", result.stderr)
        self.assertNotIn("super-secret-smtp-password", result.stderr)

    def test_production_email_enabled_by_default_keeps_smtp_requirement(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_EMAIL_HOST"] = ""
        result = _run_settings_probe(
            extra,
            "print('loaded')\n",
            unset=("DJANGO_EMAIL_ENABLED",),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_EMAIL_HOST", result.stderr)

    def test_production_loads_without_smtp_when_email_is_disabled(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_EMAIL_ENABLED"] = "False"
        extra.pop("DJANGO_EMAIL_HOST")
        extra.pop("DJANGO_EMAIL_HOST_USER")
        extra.pop("DJANGO_EMAIL_HOST_PASSWORD")
        extra.pop("DJANGO_DEFAULT_FROM_EMAIL")
        result = _run_settings_probe(
            extra,
            "print('EMAIL_ENABLED=' + str(settings.EMAIL_ENABLED))\n"
            "print('EMAIL=' + settings.EMAIL_BACKEND)\n"
            "print('DEBUG=' + str(settings.DEBUG))\n"
            "print('NOSNIFF=' + str(settings.SECURE_CONTENT_TYPE_NOSNIFF))\n",
            unset=(
                "DJANGO_EMAIL_HOST",
                "DJANGO_EMAIL_HOST_USER",
                "DJANGO_EMAIL_HOST_PASSWORD",
                "DJANGO_DEFAULT_FROM_EMAIL",
            ),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("EMAIL_ENABLED=False", result.stdout)
        self.assertIn(
            "EMAIL=django.core.mail.backends.dummy.EmailBackend",
            result.stdout,
        )
        self.assertIn("DEBUG=False", result.stdout)
        self.assertIn("NOSNIFF=True", result.stdout)
        self.assertNotIn("console.EmailBackend", result.stdout)

    def test_production_disabled_email_still_rejects_weak_secret(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_EMAIL_ENABLED"] = "False"
        extra["DJANGO_SECRET_KEY"] = "short-insecure-key"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_payment_enabled_by_default_requires_merchant_id(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["ZARINPAL_MERCHANT_ID"] = ""
        result = _run_settings_probe(
            extra,
            "print('loaded')\n",
            unset=("DJANGO_ONLINE_PAYMENT_ENABLED",),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ZARINPAL_MERCHANT_ID", result.stderr)

    def test_production_loads_without_merchant_when_payment_is_disabled(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_ONLINE_PAYMENT_ENABLED"] = "False"
        extra["ZARINPAL_MERCHANT_ID"] = ""
        extra["ZARINPAL_SANDBOX"] = "false"
        result = _run_settings_probe(
            extra,
            "print('PAY=' + str(settings.ONLINE_PAYMENT_ENABLED))\n"
            "print('SANDBOX=' + str(settings.ZARINPAL_SANDBOX))\n"
            "print('DEBUG=' + str(settings.DEBUG))\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PAY=False", result.stdout)
        self.assertIn("SANDBOX=False", result.stdout)
        self.assertIn("DEBUG=False", result.stdout)

    def test_production_disabled_payment_still_rejects_sandbox(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_ONLINE_PAYMENT_ENABLED"] = "False"
        extra["ZARINPAL_MERCHANT_ID"] = ""
        extra["ZARINPAL_SANDBOX"] = "true"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ZARINPAL_SANDBOX", result.stderr)

    def test_production_allows_http_cors_when_ssl_redirect_is_off(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["FRONTEND_BASE_URL"] = "http://parsian.example"
        extra["PUBLIC_BACKEND_URL"] = "http://api.parsian.example"
        extra["DJANGO_CORS_ALLOWED_ORIGINS"] = "http://parsian.example"
        extra["DJANGO_CSRF_TRUSTED_ORIGINS"] = "http://parsian.example"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("loaded", result.stdout)

    def test_production_rejects_http_cors_when_ssl_redirect_is_on(self):
        extra = dict(PRODUCTION_PROBE_ENV)
        extra["DJANGO_SECURE_SSL_REDIRECT"] = "True"
        extra["DJANGO_SESSION_COOKIE_SECURE"] = "True"
        extra["DJANGO_CSRF_COOKIE_SECURE"] = "True"
        extra["DJANGO_SECURE_HSTS_SECONDS"] = "31536000"
        extra["DJANGO_CORS_ALLOWED_ORIGINS"] = "http://parsian.example"
        result = _run_settings_probe(extra, "print('loaded')\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_CORS_ALLOWED_ORIGINS", result.stderr)

    def test_throttle_cache_is_database_cache(self):
        self.assertEqual(
            settings.CACHES["default"]["BACKEND"],
            "django.core.cache.backends.db.DatabaseCache",
        )
        self.assertEqual(
            settings.CACHES["default"]["LOCATION"],
            "parsian_cache",
        )

        result = _run_settings_probe(
            PRODUCTION_PROBE_ENV,
            "print(settings.CACHES['default']['BACKEND'])\n"
            "print(settings.CACHES['default']['LOCATION'])\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "django.core.cache.backends.db.DatabaseCache",
            result.stdout,
        )
        self.assertIn("parsian_cache", result.stdout)


class ProductionDocsAndHeaderTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @override_settings(DEBUG=False)
    def test_schema_and_docs_require_staff_when_debug_is_false(self):
        schema = self.client.get("/api/schema/")
        docs = self.client.get("/api/docs/")
        self.assertIn(schema.status_code, {status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN})
        self.assertIn(docs.status_code, {status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN})

        staff = User.objects.create_user(
            username="schema_staff",
            email="schema_staff@example.com",
            password="StrongPassword123!",
            is_staff=True,
        )
        login = self.client.post(
            "/auth/jwt/create/",
            {
                "username": "schema_staff",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {login.data['access']}"
        )
        staff_schema = self.client.get("/api/schema/")
        self.assertEqual(staff_schema.status_code, status.HTTP_200_OK)
        self.assertTrue(staff.is_staff)

    def test_nginx_proxy_overwrites_forwarded_headers_and_sets_csp(self):
        default_conf = (BASE_DIR / "nginx" / "conf.d" / "default.conf").read_text(
            encoding="utf-8"
        )
        location_conf = (BASE_DIR / "nginx" / "location_app.conf").read_text(
            encoding="utf-8"
        )
        proxy_conf = (BASE_DIR / "nginx" / "proxy_django.conf").read_text(
            encoding="utf-8"
        )
        nginx_conf = (BASE_DIR / "nginx" / "nginx.conf").read_text(
            encoding="utf-8"
        )

        self.assertIn("Content-Security-Policy", default_conf)
        self.assertIn("X-Content-Type-Options", default_conf)
        self.assertIn("include /etc/nginx/location_app.conf;", default_conf)
        self.assertIn("limit_req zone=auth_limit", location_conf)
        self.assertIn("zone=auth_limit", nginx_conf)
        self.assertIn("proxy_set_header X-Forwarded-For $remote_addr;", proxy_conf)
        self.assertIn("proxy_set_header X-Forwarded-Proto $scheme;", proxy_conf)
        self.assertNotIn("$proxy_add_x_forwarded_for", proxy_conf)
