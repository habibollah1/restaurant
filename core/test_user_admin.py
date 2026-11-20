from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Customer

User = get_user_model()


class CustomUserAdminCustomerInlineTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username="admin-operator",
            email="admin-operator@example.com",
            password="AdminPass123!",
        )
        self.client.force_login(self.admin_user)
        self.add_url = reverse("admin:core_customuser_add")

    def user_add_data(self, **overrides):
        data = {
            "username": "admin-created",
            "email": "admin-created@example.com",
            "password1": "StrongPass123!",
            "password2": "StrongPass123!",
            "customer-TOTAL_FORMS": "1",
            "customer-INITIAL_FORMS": "0",
            "customer-MIN_NUM_FORMS": "0",
            "customer-MAX_NUM_FORMS": "1",
            "customer-0-id": "",
            "customer-0-address": "",
            "customer-0-coordinates": "",
        }
        data.update(overrides)
        return data

    def user_change_data(self, user, customer=None, **overrides):
        joined = user.date_joined
        data = {
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_active": "on",
            "is_staff": "on" if user.is_staff else "",
            "is_superuser": "on" if user.is_superuser else "",
            "last_login_0": "",
            "last_login_1": "",
            "date_joined_0": joined.strftime("%Y-%m-%d"),
            "date_joined_1": joined.strftime("%H:%M:%S"),
            "customer-TOTAL_FORMS": "1",
            "customer-INITIAL_FORMS": "1" if customer else "0",
            "customer-MIN_NUM_FORMS": "0",
            "customer-MAX_NUM_FORMS": "1",
            "customer-0-id": str(customer.pk) if customer else "",
            "customer-0-address": customer.address if customer else "",
            "customer-0-coordinates": customer.coordinates or "" if customer else "",
        }
        data.update(overrides)
        return data

    def test_admin_can_create_user_with_customer_address(self):
        response = self.client.post(
            self.add_url,
            self.user_add_data(
                **{
                    "customer-0-address": "Tehran, Valiasr",
                    "customer-0-coordinates": "35.7, 51.4",
                }
            ),
        )

        self.assertEqual(response.status_code, 302, response.content[:500])
        user = User.objects.get(username="admin-created")
        self.assertTrue(user.check_password("StrongPass123!"))
        customer = Customer.objects.get(user=user)
        self.assertEqual(customer.address, "Tehran, Valiasr")
        self.assertEqual(customer.coordinates, "35.7, 51.4")
        self.assertEqual(Customer.objects.filter(user=user).count(), 1)

    def test_admin_can_create_user_without_customer(self):
        response = self.client.post(self.add_url, self.user_add_data())

        self.assertEqual(response.status_code, 302, response.content[:500])
        user = User.objects.get(username="admin-created")
        self.assertFalse(Customer.objects.filter(user=user).exists())

    def test_admin_rejects_customer_without_address(self):
        response = self.client.post(
            self.add_url,
            self.user_add_data(**{"customer-0-coordinates": "35.7, 51.4"}),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="admin-created").exists())
        self.assertContains(response, "address")

    def test_admin_can_add_customer_to_existing_user(self):
        user = User.objects.create_user(
            username="existing-user",
            email="existing-user@example.com",
            password="StrongPass123!",
        )
        url = reverse("admin:core_customuser_change", args=[user.pk])

        response = self.client.post(
            url,
            self.user_change_data(
                user,
                **{"customer-0-address": "Shiraz, Zand"},
            ),
        )

        self.assertEqual(response.status_code, 302, response.content[:800])
        customer = Customer.objects.get(user=user)
        self.assertEqual(customer.address, "Shiraz, Zand")

    def test_admin_can_edit_existing_customer_address(self):
        user = User.objects.create_user(
            username="existing-user",
            email="existing-user@example.com",
            password="StrongPass123!",
        )
        customer = Customer.objects.create(user=user, address="Old address")
        url = reverse("admin:core_customuser_change", args=[user.pk])

        response = self.client.post(
            url,
            self.user_change_data(
                user,
                customer,
                **{"customer-0-address": "New address"},
            ),
        )

        self.assertEqual(response.status_code, 302, response.content[:800])
        customer.refresh_from_db()
        self.assertEqual(customer.address, "New address")
        self.assertEqual(Customer.objects.filter(user=user).count(), 1)

    def test_admin_rejects_a_second_customer_for_the_same_user(self):
        user = User.objects.create_user(
            username="existing-user",
            email="existing-user@example.com",
            password="StrongPass123!",
        )
        customer = Customer.objects.create(user=user, address="Old address")
        url = reverse("admin:core_customuser_change", args=[user.pk])
        data = self.user_change_data(user, customer)
        data.update(
            {
                "customer-TOTAL_FORMS": "2",
                "customer-MAX_NUM_FORMS": "2",
                "customer-1-id": "",
                "customer-1-address": "Second address",
                "customer-1-coordinates": "",
            }
        )

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Customer.objects.filter(user=user).count(), 1)
        customer.refresh_from_db()
        self.assertEqual(customer.address, "Old address")

    def test_change_page_shows_one_empty_form_only_when_customer_is_missing(self):
        user = User.objects.create_user(
            username="existing-user",
            email="existing-user@example.com",
            password="StrongPass123!",
        )
        change_url = reverse("admin:core_customuser_change", args=[user.pk])

        missing = self.client.get(change_url)
        self.assertContains(missing, 'name="customer-TOTAL_FORMS" value="1"')

        Customer.objects.create(user=user, address="Has profile")
        present = self.client.get(change_url)
        self.assertContains(present, 'name="customer-TOTAL_FORMS" value="1"')
        self.assertContains(present, "Has profile")
        self.assertNotContains(present, 'name="customer-1-address"')


class CustomerProfileAbsenceTests(TestCase):
    def test_registration_api_still_creates_exactly_one_customer(self):
        client = APIClient()
        response = client.post(
            "/auth/users/",
            {
                "username": "registrationuser",
                "email": "registrationuser@example.com",
                "password": "StrongPass123!",
                "address": "Tehran, Iran",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="registrationuser")
        customers = Customer.objects.filter(user=user)
        self.assertEqual(customers.count(), 1)
        self.assertEqual(customers.get().address, "Tehran, Iran")

    def test_user_without_customer_still_cannot_open_current_cart(self):
        user = User.objects.create_user(
            username="profileless",
            email="profileless@example.com",
            password="StrongPass123!",
        )
        client = APIClient()
        client.force_authenticate(user=user)

        response = client.get("/carts/current/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Customer.objects.filter(user=user).exists())
