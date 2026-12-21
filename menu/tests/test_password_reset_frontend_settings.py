from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


BASE_DIR = Path(__file__).resolve().parents[2]


class PasswordResetFrontendSettingsTests(SimpleTestCase):
    def test_djoser_password_reset_targets_frontend_origin(self):
        self.assertEqual(
            settings.DJOSER["PASSWORD_RESET_CONFIRM_URL"],
            "password-reset/{uid}/{token}",
        )
        self.assertEqual(
            settings.DJOSER["EMAIL_FRONTEND_PROTOCOL"],
            settings.FRONTEND_BASE_URL.split("://", 1)[0],
        )
        self.assertEqual(
            settings.DJOSER["EMAIL_FRONTEND_DOMAIN"],
            settings.FRONTEND_BASE_URL.split("://", 1)[1],
        )

    def test_spa_defines_password_reset_routes(self):
        routes = (
            BASE_DIR / "frontend" / "src" / "routes" / "index.jsx"
        ).read_text(encoding="utf-8")
        self.assertIn('path="password-reset"', routes)
        self.assertIn('path="password-reset/:uid/:token"', routes)
        self.assertIn("PasswordResetConfirmPage", routes)
        self.assertIn("PasswordResetRequestPage", routes)
