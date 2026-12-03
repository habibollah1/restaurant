
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings

from config.settings import _validate_absolute_base_url
from payments.url_utils import (
    build_frontend_payment_redirect_url,
    build_zarinpal_callback_url,
)


class AbsoluteBaseUrlValidationTests(SimpleTestCase):

    def test_accepts_https_origin(self):
        self.assertEqual(
            _validate_absolute_base_url(
                "https://pay.example.com/",
                setting_name="PUBLIC_BACKEND_URL",
                require_https=True,
            ),
            "https://pay.example.com",
        )

    def test_rejects_http_when_https_required(self):
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "http://pay.example.com",
                setting_name="PUBLIC_BACKEND_URL",
                require_https=True,
            )

    def test_rejects_userinfo(self):
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "https://user:pass@pay.example.com",
                setting_name="FRONTEND_BASE_URL",
                require_https=True,
            )

    def test_rejects_path_query_and_fragment(self):
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "https://pay.example.com/app",
                setting_name="FRONTEND_BASE_URL",
                require_https=True,
            )
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "https://pay.example.com?x=1",
                setting_name="FRONTEND_BASE_URL",
                require_https=True,
            )
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "https://pay.example.com#x",
                setting_name="FRONTEND_BASE_URL",
                require_https=True,
            )

    def test_rejects_empty(self):
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "   ",
                setting_name="FRONTEND_BASE_URL",
                require_https=False,
            )

    def test_accepts_localhost_http_when_https_not_required(self):
        self.assertEqual(
            _validate_absolute_base_url(
                "http://127.0.0.1:8000/",
                setting_name="PUBLIC_BACKEND_URL",
                require_https=False,
            ),
            "http://127.0.0.1:8000",
        )

    def test_accepts_hostname_with_port(self):
        self.assertEqual(
            _validate_absolute_base_url(
                "https://api.example.com:8443",
                setting_name="PUBLIC_BACKEND_URL",
                require_https=True,
            ),
            "https://api.example.com:8443",
        )

    def test_rejects_base_path_prefix_explicitly(self):
        # Subpath installs are intentionally unsupported to avoid wrong
        # callback/redirect composition; operators must use a pure origin.
        with self.assertRaises(ImproperlyConfigured):
            _validate_absolute_base_url(
                "https://example.com/shop",
                setting_name="PUBLIC_BACKEND_URL",
                require_https=True,
            )


@override_settings(
    FRONTEND_BASE_URL="https://front.example",
    PUBLIC_BACKEND_URL="https://api.example",
)
class PaymentUrlBuilderTests(SimpleTestCase):

    def test_callback_url_uses_public_backend_and_reverse(self):
        self.assertEqual(
            build_zarinpal_callback_url(),
            "https://api.example/payments/callback/",
        )

    def test_frontend_redirect_is_fixed_and_includes_safe_query(self):
        url = build_frontend_payment_redirect_url(
            outcome="success",
            order_id=42,
        )
        self.assertTrue(
            url.startswith("https://front.example/payment/success?")
        )
        self.assertIn("order_id=42", url)
        self.assertIn("result=success", url)
        self.assertNotIn("Authority", url)

    def test_frontend_redirect_rejects_open_outcome(self):
        with self.assertRaises(ValueError):
            build_frontend_payment_redirect_url(outcome="//evil.example")

    def test_frontend_redirect_accepts_finalization_notice(self):
        url = build_frontend_payment_redirect_url(
            outcome="pending",
            order_id=7,
            notice="finalization_pending",
        )
        self.assertIn("result=pending", url)
        self.assertIn("notice=finalization_pending", url)
        self.assertNotIn("success", url.split("pending", 1)[0])

    def test_frontend_redirect_rejects_unknown_notice(self):
        with self.assertRaises(ValueError):
            build_frontend_payment_redirect_url(
                outcome="pending",
                notice="success",
            )
