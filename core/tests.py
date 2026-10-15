from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from django.utils import timezone
from datetime import timedelta

from rest_framework_simplejwt.tokens import AccessToken

from menu.models import Customer

User = get_user_model()


class UserRegistrationAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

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
