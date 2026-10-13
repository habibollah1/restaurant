from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Customer

User = get_user_model()


class CustomerAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="customeradmin",
            email="customeradmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

        self.user = User.objects.create_user(
            username="customerapiuser",
            email="customerapiuser@example.com",
            password="UserPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
            coordinates="35.7, 51.4",
        )

        self.other_user = User.objects.create_user(
            username="othercustomer",
            email="othercustomer@example.com",
            password="UserPass123!",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )

        self.other_admin = User.objects.create_user(
            username="customeradmin2",
            email="customeradmin2@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

    def get_access_token(self, username, password):
        response = self.client.post(
            "/auth/jwt/create/",
            {
                "username": username,
                "password": password,
            },
            format="json",
        )
        return response.data["access"]

    def test_authenticated_user_can_get_customer_me(self):
        token = self.get_access_token("customerapiuser", "UserPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.get("/customers/me/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.customer.id)
        self.assertEqual(response.data["user"], self.user.id)
        self.assertEqual(response.data["address"], "Tehran, Iran")
        self.assertEqual(response.data["coordinates"], "35.7, 51.4")

    def test_customer_me_requires_authentication(self):
        response = self.client.get("/customers/me/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_customer_me_rejects_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="JWT invalid-token")

        response = self.client.get("/customers/me/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_update_customer_me(self):
        token = self.get_access_token("customerapiuser", "UserPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.put(
            "/customers/me/",
            {
                "address": "Updated Address",
                "coordinates": "36.0, 51.0",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["address"], "Updated Address")
        self.assertEqual(response.data["coordinates"], "36.0, 51.0")

        self.customer.refresh_from_db()
        self.assertEqual(self.customer.address, "Updated Address")
        self.assertEqual(self.customer.coordinates, "36.0, 51.0")

    def test_customer_user_field_is_read_only(self):
        token = self.get_access_token("customerapiuser", "UserPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.put(
            "/customers/me/",
            {
                "user": self.other_user.id,
                "address": "Address",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"], self.user.id)

        self.customer.refresh_from_db()
        self.assertEqual(self.customer.user, self.user)

    def test_authenticated_user_without_customer_profile_gets_not_found(self):
        profileless_user = User.objects.create_user(
            username="profileless",
            email="profileless@example.com",
            password="UserPass123!",
        )
        token = self.get_access_token("profileless", "UserPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.get("/customers/me/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_regular_user_cannot_list_all_customers(self):
        token = self.get_access_token("customerapiuser", "UserPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.get("/customers/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_regular_user_cannot_retrieve_other_customer(self):
        token = self.get_access_token("customerapiuser", "UserPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.get(f"/customers/{self.other_customer.id}/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_list_customers(self):
        token = self.get_access_token("customeradmin", "AdminPass123!")

        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.get("/customers/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertGreaterEqual(len(response.data), 2)
''