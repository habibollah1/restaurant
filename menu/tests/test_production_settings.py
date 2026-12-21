import os
import subprocess
import sys

from django.test import SimpleTestCase


def _run_settings_probe(extra_env):
    env = os.environ.copy()
    env.update(extra_env)
    env["DJANGO_SETTINGS_MODULE"] = "config.settings"
    script = (
        "import django\n"
        "django.setup()\n"
        "from django.conf import settings\n"
        "print('DEBUG=' + str(settings.DEBUG))\n"
        "print('TOOLBAR=' + str('debug_toolbar' in settings.INSTALLED_APPS))\n"
        "print('TOOLBAR_MW=' + str(any('DebugToolbarMiddleware' in item for item in settings.MIDDLEWARE)))\n"
    )
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=os.getcwd(),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class ProductionSettingsTest(SimpleTestCase):
    def test_development_keeps_debug_behavior(self):
        result = _run_settings_probe({
            "DJANGO_ENV": "development",
            "DJANGO_DEBUG": "True",
        })

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DEBUG=True", result.stdout)
        self.assertIn("TOOLBAR=True", result.stdout)
        self.assertIn("TOOLBAR_MW=True", result.stdout)

    def test_production_disables_debug_and_toolbar(self):
        result = _run_settings_probe({
            "DJANGO_ENV": "production",
            "DJANGO_DEBUG": "True",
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
        })

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DEBUG=False", result.stdout)
        self.assertIn("TOOLBAR=False", result.stdout)
        self.assertIn("TOOLBAR_MW=False", result.stdout)

    def test_production_rejects_missing_secret_key(self):
        result = _run_settings_probe({
            "DJANGO_ENV": "production",
            "DJANGO_DEBUG": "False",
            "DJANGO_ALLOWED_HOSTS": "parsian.example",
            "DJANGO_HEALTHCHECK_HOST": "parsian.example",
            "FRONTEND_BASE_URL": "https://parsian.example",
            "PUBLIC_BACKEND_URL": "https://api.parsian.example",
            "DJANGO_SECRET_KEY": "",
        })

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)
        self.assertNotIn("production-settings-test-key", result.stderr)

    def test_production_rejects_weak_secret_key(self):
        result = _run_settings_probe({
            "DJANGO_ENV": "production",
            "DJANGO_DEBUG": "False",
            "DJANGO_ALLOWED_HOSTS": "parsian.example",
            "DJANGO_HEALTHCHECK_HOST": "parsian.example",
            "FRONTEND_BASE_URL": "https://parsian.example",
            "PUBLIC_BACKEND_URL": "https://api.parsian.example",
            "DJANGO_SECRET_KEY": "short-insecure-key",
        })

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)
        self.assertNotIn("short-insecure-key", result.stderr)
