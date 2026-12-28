from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


@override_settings(
    EMAIL_ENABLED=False,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class DisabledEmailAccountRecoveryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        mail.outbox = []
        self.user = User.objects.create_user(
            username="recover_user",
            email="recover_user@example.com",
            password="StrongPassword123!",
        )

    def _assert_generic_unavailable(self, known, unknown, secret_values):
        self.assertEqual(known.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(unknown.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(known.content, unknown.content)
        self.assertEqual(len(mail.outbox), 0)
        for response in (known, unknown):
            body = response.content.decode("utf-8", errors="replace")
            self.assertIn("Account recovery is temporarily unavailable.", body)
            for secret in secret_values:
                self.assertNotIn(secret, body)

    def test_password_reset_returns_503_without_revealing_account(self):
        known = self.client.post(
            "/auth/users/reset_password/",
            {"email": "recover_user@example.com"},
            format="json",
        )
        unknown = self.client.post(
            "/auth/users/reset_password/",
            {"email": "missing_user@example.com"},
            format="json",
        )
        self._assert_generic_unavailable(
            known,
            unknown,
            (
                "recover_user@example.com",
                "missing_user@example.com",
                "recover_user",
            ),
        )

    def test_username_reset_returns_503_without_revealing_account(self):
        known = self.client.post(
            "/auth/users/reset_username/",
            {"email": "recover_user@example.com"},
            format="json",
        )
        unknown = self.client.post(
            "/auth/users/reset_username/",
            {"email": "missing_user@example.com"},
            format="json",
        )
        self._assert_generic_unavailable(
            known,
            unknown,
            (
                "recover_user@example.com",
                "missing_user@example.com",
                "recover_user",
            ),
        )


@override_settings(
    EMAIL_ENABLED=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class EnabledEmailAccountRecoveryTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        mail.outbox = []
        self.user = User.objects.create_user(
            username="enabled_recover_user",
            email="enabled_recover_user@example.com",
            password="StrongPassword123!",
        )

    def test_password_reset_keeps_previous_success_behavior(self):
        known = self.client.post(
            "/auth/users/reset_password/",
            {"email": "enabled_recover_user@example.com"},
            format="json",
        )
        unknown = self.client.post(
            "/auth/users/reset_password/",
            {"email": "missing_enabled_user@example.com"},
            format="json",
        )
        self.assertEqual(known.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(unknown.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(known.content, unknown.content)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["enabled_recover_user@example.com"])

    def test_username_reset_keeps_previous_success_behavior(self):
        djoser = {
            **settings.DJOSER,
            "USERNAME_RESET_CONFIRM_URL": "username-reset/{uid}/{token}",
        }
        with override_settings(DJOSER=djoser):
            known = self.client.post(
                "/auth/users/reset_username/",
                {"email": "enabled_recover_user@example.com"},
                format="json",
            )
            unknown = self.client.post(
                "/auth/users/reset_username/",
                {"email": "missing_enabled_user@example.com"},
                format="json",
            )
        self.assertEqual(known.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(unknown.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(known.content, unknown.content)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["enabled_recover_user@example.com"])
