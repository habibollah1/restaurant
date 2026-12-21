from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from djoser import utils as djoser_utils
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class JWTPasswordChangeSecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        self.password = "StrongPassword123!"
        self.user = User.objects.create_user(
            username="jwt_password_user",
            email="jwt_password@example.com",
            password=self.password,
        )

    def obtain_token_pair(self, password=None):
        response = self.client.post(
            "/auth/jwt/create/",
            {
                "username": "jwt_password_user",
                "password": password or self.password,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data

    def test_access_and_refresh_lifetimes_are_configured(self):
        from datetime import timedelta
        from django.conf import settings

        self.assertEqual(
            settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"],
            timedelta(minutes=10),
        )
        self.assertEqual(
            settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"],
            timedelta(days=7),
        )
        self.assertTrue(settings.SIMPLE_JWT["ROTATE_REFRESH_TOKENS"])
        self.assertTrue(settings.SIMPLE_JWT["BLACKLIST_AFTER_ROTATION"])

    def test_password_change_blacklists_existing_refresh_token(self):
        tokens = self.obtain_token_pair()
        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {tokens['access']}"
        )

        response = self.client.post(
            "/auth/users/set_password/",
            {
                "current_password": self.password,
                "new_password": "AnotherStrongPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        refresh_response = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        new_tokens = self.obtain_token_pair("AnotherStrongPass123!")
        self.assertIn("refresh", new_tokens)

    def test_password_reset_confirm_blacklists_existing_refresh_token(self):
        tokens = self.obtain_token_pair()
        uid = djoser_utils.encode_uid(self.user.pk)
        token = default_token_generator.make_token(self.user)

        response = self.client.post(
            "/auth/users/reset_password_confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "ResetStrongPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        refresh_response = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_refresh_token_cannot_be_reused_after_rotation(self):
        tokens = self.obtain_token_pair()
        first = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        reused = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(reused.status_code, status.HTTP_401_UNAUTHORIZED)

        still_valid = RefreshToken(first.data["refresh"])
        self.assertTrue(still_valid["jti"])


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class PasswordResetSecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        cache.clear()
        mail.outbox = []
        self.user = User.objects.create_user(
            username="reset_user",
            email="reset_user@example.com",
            password="StrongPassword123!",
        )

    def test_unknown_email_does_not_reveal_account_existence(self):
        known = self.client.post(
            "/auth/users/reset_password/",
            {"email": "reset_user@example.com"},
            format="json",
        )
        unknown = self.client.post(
            "/auth/users/reset_password/",
            {"email": "missing_user@example.com"},
            format="json",
        )

        self.assertEqual(known.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(unknown.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(known.content, unknown.content)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("missing_user@example.com", unknown.content.decode())

    def test_reset_email_is_sent_only_to_the_account_owner(self):
        response = self.client.post(
            "/auth/users/reset_password/",
            {"email": "reset_user@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["reset_user@example.com"])

    @override_settings(DEBUG=False)
    def test_smtp_failure_does_not_leak_mail_or_account_details(self):
        with patch(
            "django.core.mail.EmailMultiAlternatives.send",
            side_effect=RuntimeError("smtp-secret-detail reset_user@example.com"),
        ):
            response = self.client.post(
                "/auth/users/reset_password/",
                {"email": "reset_user@example.com"},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        body = response.content.decode("utf-8", errors="replace")
        self.assertNotIn("smtp-secret-detail", body)
        self.assertNotIn("reset_user@example.com", body)
        self.assertNotIn("Traceback", body)
        self.assertNotIn("RuntimeError", body)
