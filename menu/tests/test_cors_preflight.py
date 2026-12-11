from corsheaders.defaults import default_headers
from django.conf import settings
from django.test import SimpleTestCase, override_settings

PREFLIGHT_ORIGIN = "http://127.0.0.1:5173"


class GuestCartCorsPreflightTests(SimpleTestCase):
    def test_settings_keep_default_headers_and_allow_cart_token(self):
        configured = {header.lower() for header in settings.CORS_ALLOW_HEADERS}

        self.assertTrue(set(default_headers).issubset(configured))
        self.assertIn("x-cart-token", configured)
        self.assertFalse(settings.CORS_ALLOW_CREDENTIALS)
        self.assertIsInstance(settings.CORS_ALLOWED_ORIGINS, list)

    @override_settings(CORS_ALLOWED_ORIGINS=[PREFLIGHT_ORIGIN])
    def test_cart_preflight_allows_cart_token_without_dropping_defaults(self):
        response = self.client.options(
            "/carts/1/",
            HTTP_ORIGIN=PREFLIGHT_ORIGIN,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="x-cart-token,accept",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            PREFLIGHT_ORIGIN,
        )

        allowed = {
            part.strip().lower()
            for part in response.headers.get("Access-Control-Allow-Headers", "").split(",")
            if part.strip()
        }
        self.assertTrue(set(default_headers).issubset(allowed))
        self.assertIn("x-cart-token", allowed)
