from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Coupon

User = get_user_model()


class CouponAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="couponadmin",
            email="couponadmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

        self.user = User.objects.create_user(
            username="couponuser",
            email="couponuser@example.com",
            password="UserPass123!",
        )

        self.coupon = Coupon.objects.create(
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal("100.00"),
            max_usage=10,
            active=True,
        )

    def future_expiration_date(self):
        return timezone.now() + timedelta(days=7)

    def test_unauthenticated_user_cannot_list_coupons(self):
        response = self.client.get("/coupons/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_cannot_list_coupons(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/coupons/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_list_coupons(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get("/coupons/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertGreaterEqual(len(response.data), 1)

    def test_regular_user_cannot_create_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "20.00",
                "discount_type": "percent",
                "expiration_date": self.future_expiration_date(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Coupon.objects.count(), 1)

    def test_admin_can_create_percent_coupon(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "10.00",
                "discount_type": "percent",
                "expiration_date": self.future_expiration_date(),
                "minimum_purchase": "100.00",
                "max_usage": 5,
                "active": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["discount"], "10.00")
        self.assertEqual(response.data["discount_type"], "percent")
        self.assertEqual(response.data["max_usage"], 5)
        self.assertTrue(response.data["active"])
        self.assertEqual(len(response.data["code"]), 10)

    def test_admin_can_create_fixed_amount_coupon(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "50.00",
                "discount_type": "amount",
                "expiration_date": self.future_expiration_date(),
                "minimum_purchase": "100.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["discount"], "50.00")
        self.assertEqual(response.data["discount_type"], "amount")
        self.assertEqual(len(response.data["code"]), 10)

    def test_admin_can_retrieve_coupon(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(f"/coupons/{self.coupon.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.coupon.id)
        self.assertEqual(response.data["code"], self.coupon.code)
        self.assertEqual(response.data["discount"], "20.00")
        self.assertEqual(response.data["discount_type"], "percent")

    def test_admin_can_update_coupon(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"/coupons/{self.coupon.id}/",
            {
                "discount": "30.00",
                "minimum_purchase": "200.00",
                "active": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.coupon.refresh_from_db()

        self.assertEqual(self.coupon.discount, Decimal("30.00"))
        self.assertEqual(self.coupon.minimum_purchase, Decimal("200.00"))
        self.assertFalse(self.coupon.active)

    def test_admin_can_delete_coupon(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(f"/coupons/{self.coupon.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Coupon.objects.filter(pk=self.coupon.id).exists()
        )

    def test_admin_create_coupon_requires_expiration_date(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "20.00",
                "discount_type": "percent",
                "minimum_purchase": "100.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("expiration_date", response.data)

    def test_admin_create_coupon_rejects_invalid_discount_type(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "20.00",
                "discount_type": "invalid",
                "expiration_date": self.future_expiration_date(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("discount_type", response.data)

    def test_admin_create_rejects_percent_over_100(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "150.00",
                "discount_type": "percent",
                "expiration_date": self.future_expiration_date(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("discount", response.data)

    def test_admin_can_create_amount_coupon_over_100(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/coupons/",
            {
                "discount": "150.00",
                "discount_type": "amount",
                "expiration_date": self.future_expiration_date(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["discount"], "150.00")
