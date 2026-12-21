from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory
from django.utils import timezone
from datetime import timedelta
from django.core.cache import cache
from django.test import override_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.tokens import AccessToken
from unittest.mock import patch
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle

from menu.models import Customer

User = get_user_model()


class UserRegistrationAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def get_future_expiration_date(self):
        from django.utils import timezone

        return timezone.now()

    def valid_registration_data(self, **overrides):
        data = {
            "username": "registrationuser",
            "email": "registrationuser@example.com",
            "password": "StrongPass123!",
            "first_name": "Ali",
            "last_name": "Ahmadi",
            "address": "Tehran, Iran",
        }
        data.update(overrides)
        return data

    def test_successful_registration_creates_user_and_customer(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["username"], "registrationuser")
        self.assertEqual(response.data["email"], "registrationuser@example.com")
        self.assertEqual(response.data["first_name"], "Ali")
        self.assertEqual(response.data["last_name"], "Ahmadi")
        self.assertNotIn("address", response.data)

        user = User.objects.get(username="registrationuser")
        self.assertEqual(user.email, "registrationuser@example.com")
        self.assertTrue(user.check_password("StrongPass123!"))

        customer = Customer.objects.get(user=user)
        self.assertEqual(customer.address, "Tehran, Iran")

    def test_registration_requires_username(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(username=""),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_registration_requires_email(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(email=""),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_registration_requires_password(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(password=""),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_registration_requires_address(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(address=""),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("address", response.data)

    def test_registration_rejects_invalid_email(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(email="not-an-email"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_registration_rejects_address_longer_than_max_length(self):
        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(address="A" * 101),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("address", response.data)

    def test_registration_rejects_duplicate_username(self):
        self.client.post(
            "/auth/users/",
            self.valid_registration_data(),
            format="json",
        )

        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(
                email="another@example.com",
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_registration_rejects_duplicate_email(self):
        self.client.post(
            "/auth/users/",
            self.valid_registration_data(),
            format="json",
        )

        response = self.client.post(
            "/auth/users/",
            self.valid_registration_data(
                username="anotherusername",
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_registered_user_can_obtain_jwt_token(self):
        self.client.post(
            "/auth/users/",
            self.valid_registration_data(),
            format="json",
        )

        token_response = self.client.post(
            "/auth/jwt/create/",
            {
                "username": "registrationuser",
                "password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", token_response.data)
        self.assertTrue(token_response.data["access"])

        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {token_response.data['access']}"
        )

        me_response = self.client.get("/auth/users/me/")

        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertEqual(me_response.data["username"], "registrationuser")

    def test_token_authentication_rejects_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="JWT invalid-token")

        response = self.client.get("/auth/users/me/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_authentication_requires_token(self):
        response = self.client.get("/auth/users/me/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def get_customer(self):
        user = User.objects.get(username="registrationuser")
        return Customer.objects.get(user=user)

    def test_customer_me_requires_authentication(self):
        response = self.client.get("/customers/me/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CustomUserCustomerModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="customerrelationuser",
            email="customerrelationuser@example.com",
            password="StrongPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
            coordinates="35.7, 51.4",
        )

    def test_custom_user_can_have_one_customer(self):
        self.assertEqual(
            User.objects.get(pk=self.user.pk).customer,
            self.customer,
        )

    def test_duplicate_customer_for_same_user_is_rejected_by_one_to_one(self):
        from django.db import IntegrityError

        with self.assertRaises(IntegrityError):
            Customer.objects.create(
                user=self.user,
                address="Another address",
            )

    def test_customer_user_relation_is_protected(self):
        from django.db.models import ProtectedError

        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_customer_coordinates_and_address_are_stored(self):
        self.assertEqual(self.customer.address, "Tehran, Iran")
        self.assertEqual(self.customer.coordinates, "35.7, 51.4")
''


class JWTAuthenticationHardeningTests (TestCase):

    def setUp(self):
        self.client = APIClient()

    def _register_and_login(self):
        username = "jwt-hardening-user"

        registration_response = self.client.post(
            "/auth/users/",
            {
                "username": username,
                "email": f"{username}@example.com",
                "password": "StrongPass123!",
                "first_name": "JWT",
                "last_name": "User",
                "address": "Tehran, Iran",
            },
            format="json",
        )
        self.assertEqual(
            registration_response.status_code,
            status.HTTP_201_CREATED,
        )

        token_response = self.client.post(
            "/auth/jwt/create/",
            {
                "username": username,
                "password": "StrongPass123!",
            },
            format="json",
        )
        self.assertEqual(
            token_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertIn("access", token_response.data)

        return username, token_response.data["access"]

    def test_jwt_authentication_rejects_expired_access_token(self):
        username, valid_token = self._register_and_login()

        user = User.objects.get(username=username)
        expired_token = AccessToken.for_user(user)
        expired_token.set_exp(
            from_time=timezone.now() - timedelta(days=2),
            lifetime=timedelta(hours=1),
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {expired_token}"
        )

        response = self.client.get("/auth/users/me/")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_jwt_authentication_rejects_tampered_signature(self):
        username, valid_token = self._register_and_login()

        parts = valid_token.split(".")
        self.assertEqual(len(parts), 3)

        signature = parts[2]
        replacement = "a" if signature[-1] != "a" else "b"
        tampered_token = f"{parts[0]}.{parts[1]}.{signature[:-1]}{replacement}"

        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {tampered_token}"
        )

        response = self.client.get("/auth/users/me/")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_jwt_authentication_rejects_wrong_authorization_scheme(self):
        username, valid_token = self._register_and_login()

        for scheme in ("Bearer", "Token"):
            with self.subTest(scheme=scheme):
                self.client.credentials(
                    HTTP_AUTHORIZATION=f"{scheme} {valid_token}"
                )

                response = self.client.get("/auth/users/me/")

                self.assertEqual(
                    response.status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )

    def test_jwt_authentication_rejects_inactive_user(self):
        username, valid_token = self._register_and_login()

        user = User.objects.get(username=username)
        user.is_active = False
        user.save(update_fields=["is_active"])

        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {valid_token}"
        )

        response = self.client.get("/auth/users/me/")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class AuthThrottlingTests(TestCase):

    TEST_THROTTLE_RATES = {
        "register": "1/minute",
        "login": "1/minute",
        "password_reset": "1/minute",
        "activation": "1/minute",
        "token_refresh": "1/minute",
        "token_verify": "1/minute",
        "set_password": "1/minute",
        "username_reset": "1/minute",
        "token_blacklist": "1/minute",
    }

    def setUp(self):
        self.client = APIClient()
        cache.clear()

        self.throttle_rates_patcher = patch.object(
            ScopedRateThrottle,
            "THROTTLE_RATES",
            self.TEST_THROTTLE_RATES,
        )
        self.throttle_rates_patcher.start()
        self.addCleanup(self.throttle_rates_patcher.stop)

    def create_user(
        self,
        username="throttle_user",
        email="throttle@example.com",
        password="StrongPassword123!",
    ):
        return User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

    def assert_throttled(self, first_response, second_response):
        self.assertNotEqual(
            first_response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
            "The first request should not be throttled.",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
            (
                "The second request should be throttled. "
                f"First response: {first_response.status_code}, "
                f"second response: {second_response.status_code}"
            ),
        )

    def test_registration_throttle(self):
        payload = {
            "username": "new_throttle_user",
            "email": "new_throttle@example.com",
            "password": "StrongPassword123!",
            "address": "Test address",
        }

        first_response = self.client.post(
            "/auth/users/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/users/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    def test_login_throttle(self):
        self.create_user()

        payload = {
            "username": "throttle_user",
            "password": "StrongPassword123!",
        }

        first_response = self.client.post(
            "/auth/jwt/create/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/jwt/create/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    @override_settings(
        DJOSER={
            "PASSWORD_RESET_CONFIRM_URL": "password/reset/confirm/{uid}/{token}",
        },
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
    def test_password_reset_throttle(self):
        self.create_user()

        payload = {
            "email": "throttle@example.com",
        }

        first_response = self.client.post(
            "/auth/users/reset_password/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/users/reset_password/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    def test_resend_activation_throttle(self):
        user = self.create_user()
        user.is_active = False
        user.save(update_fields=["is_active"])

        payload = {
            "email": "throttle@example.com",
        }

        first_response = self.client.post(
            "/auth/users/resend_activation/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/users/resend_activation/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    def test_token_refresh_throttle(self):
        user = self.create_user()
        refresh_token = RefreshToken.for_user(user)

        payload = {
            "refresh": str(refresh_token),
        }

        first_response = self.client.post(
            "/auth/jwt/refresh/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/jwt/refresh/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    def test_token_verify_throttle(self):
        user = self.create_user()
        access_token = AccessToken.for_user(user)

        payload = {
            "token": str(access_token),
        }

        first_response = self.client.post(
            "/auth/jwt/verify/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/jwt/verify/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    def test_set_password_throttle(self):
        user = self.create_user()
        self.client.force_authenticate(user=user)

        payload = {
            "current_password": "StrongPassword123!",
            "new_password": "AnotherStrongPass123!",
        }

        first_response = self.client.post(
            "/auth/users/set_password/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/users/set_password/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    @override_settings(
        DJOSER={
            "USERNAME_RESET_CONFIRM_URL": "username/reset/confirm/{uid}/{token}",
        },
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
    def test_username_reset_actions_share_throttle(self):
        self.create_user()

        first_response = self.client.post(
            "/auth/users/reset_username/",
            {"email": "throttle@example.com"},
            format="json",
        )

        second_response = self.client.post(
            "/auth/users/reset_username_confirm/",
            {
                "uid": "invalid",
                "token": "invalid",
                "new_username": "throttled_new_name",
            },
            format="json",
        )

        self.assert_throttled(first_response, second_response)

    def test_token_blacklist_throttle(self):
        user = self.create_user()
        refresh_token = RefreshToken.for_user(user)

        payload = {
            "refresh": str(refresh_token),
        }

        first_response = self.client.post(
            "/auth/jwt/logout/",
            payload,
            format="json",
        )

        second_response = self.client.post(
            "/auth/jwt/logout/",
            payload,
            format="json",
        )

        self.assert_throttled(first_response, second_response)


class ThrottleClientIdentTests(SimpleTestCase):

    def test_same_remote_addr_ignores_different_forwarded_for(self):
        factory = APIRequestFactory()
        throttle = AnonRateThrottle()

        first_request = factory.post(
            "/auth/jwt/create/",
            REMOTE_ADDR="10.0.0.5",
            HTTP_X_FORWARDED_FOR="1.1.1.1",
        )
        second_request = factory.post(
            "/auth/jwt/create/",
            REMOTE_ADDR="10.0.0.5",
            HTTP_X_FORWARDED_FOR="8.8.8.8",
        )

        first_ident = throttle.get_ident(first_request)
        second_ident = throttle.get_ident(second_request)

        self.assertEqual(first_ident, "10.0.0.5")
        self.assertEqual(second_ident, "10.0.0.5")
        self.assertEqual(first_ident, second_ident)


class JWTRefreshRotationTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="jwt_rotation_user",
            email="jwt_rotation@example.com",
            password="StrongPassword123!",
        )

    def obtain_refresh_token(self):
        response = self.client.post(
            "/auth/jwt/create/",
            {
                "username": "jwt_rotation_user",
                "password": "StrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)

        return response.data["refresh"]

    def test_refresh_token_rotation_blacklists_old_token(self):
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
        )

        old_refresh = self.obtain_refresh_token()
        old_token = RefreshToken(old_refresh)
        old_jti = old_token["jti"]

        first_response = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": old_refresh},
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access", first_response.data)
        self.assertIn("refresh", first_response.data)

        new_refresh = first_response.data["refresh"]

        self.assertNotEqual(old_refresh, new_refresh)

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=old_jti
            ).exists()
        )

        old_token_response = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": old_refresh},
            format="json",
        )

        self.assertEqual(
            old_token_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        new_token_response = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": new_refresh},
            format="json",
        )

        self.assertEqual(
            new_token_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access", new_token_response.data)
        self.assertIn("refresh", new_token_response.data)


class JWTLogoutTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        cache.clear()

    def create_user(
        self,
        username="jwt_logout_user",
        email="jwt_logout@example.com",
        password="StrongPassword123!",
    ):
        return User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

    def obtain_token_pair(self, username, password):
        response = self.client.post(
            "/auth/jwt/create/",
            {
                "username": username,
                "password": password,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)
        return response.data

    def test_logout_blacklists_refresh_token(self):
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
        )

        self.create_user()
        tokens = self.obtain_token_pair(
            "jwt_logout_user",
            "StrongPassword123!",
        )
        refresh = tokens["refresh"]
        refresh_jti = RefreshToken(refresh)["jti"]

        response = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": refresh},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            BlacklistedToken.objects.filter(token__jti=refresh_jti).exists()
        )

    def test_refresh_is_rejected_after_logout(self):
        self.create_user()
        tokens = self.obtain_token_pair(
            "jwt_logout_user",
            "StrongPassword123!",
        )
        refresh = tokens["refresh"]

        logout_response = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        refresh_response = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_logout_again_with_same_refresh_is_rejected(self):
        self.create_user()
        tokens = self.obtain_token_pair(
            "jwt_logout_user",
            "StrongPassword123!",
        )
        refresh = tokens["refresh"]

        first_logout = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(first_logout.status_code, status.HTTP_200_OK)

        second_logout = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(
            second_logout.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_logout_rejects_invalid_refresh_token(self):
        response = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": "not-a-valid-refresh-token"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_rejects_expired_refresh_token(self):
        user = self.create_user()
        expired_refresh = RefreshToken.for_user(user)
        expired_refresh.set_exp(
            from_time=timezone.now() - timedelta(days=2),
            lifetime=timedelta(hours=1),
        )

        response = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": str(expired_refresh)},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_does_not_affect_another_users_refresh_token(self):
        self.create_user(
            username="jwt_logout_user_a",
            email="jwt_logout_a@example.com",
        )
        self.create_user(
            username="jwt_logout_user_b",
            email="jwt_logout_b@example.com",
        )

        tokens_a = self.obtain_token_pair(
            "jwt_logout_user_a",
            "StrongPassword123!",
        )
        tokens_b = self.obtain_token_pair(
            "jwt_logout_user_b",
            "StrongPassword123!",
        )

        logout_a = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": tokens_a["refresh"]},
            format="json",
        )
        self.assertEqual(logout_a.status_code, status.HTTP_200_OK)

        refresh_b = self.client.post(
            "/auth/jwt/refresh/",
            {"refresh": tokens_b["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_b.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_b.data)
        self.assertIn("refresh", refresh_b.data)

    def test_access_token_remains_valid_after_logout(self):
        self.create_user()
        tokens = self.obtain_token_pair(
            "jwt_logout_user",
            "StrongPassword123!",
        )

        logout_response = self.client.post(
            "/auth/jwt/logout/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {tokens['access']}"
        )
        me_response = self.client.get("/auth/users/me/")
        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertEqual(me_response.data["username"], "jwt_logout_user")

