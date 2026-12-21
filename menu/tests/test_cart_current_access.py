from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Cart, Category, Coupon, Customer, Food


User = get_user_model()


class CartCurrentAccessAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="currentowner",
            email="currentowner@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Current Address",
        )
        self.other_user = User.objects.create_user(
            username="currentother",
            email="currentother@example.com",
            password="TestPass123!",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )
        self.category = Category.objects.create(name="Current Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Current Food",
            description="Food",
            price="100.00",
        )

    def create_guest_cart(self):
        response = self.client.post("/carts/")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return response.data["id"], response.data["guest_token"]

    def test_authenticated_user_can_get_current_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/carts/current/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cart = Cart.objects.get(pk=response.data["id"])
        self.assertEqual(cart.customer_id, self.customer.id)
        self.assertTrue(cart.is_active)

    def test_guest_can_get_current_cart_with_valid_token(self):
        cart_id, token = self.create_guest_cart()

        response = self.client.get(
            "/carts/current/",
            HTTP_X_CART_TOKEN=token,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(cart_id))
        self.assertEqual(
            Cart.objects.get(pk=cart_id).guest_token,
            token,
        )

    def test_current_cart_without_jwt_and_guest_token_is_rejected(self):
        response = self.client.get("/carts/current/")

        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertNotEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_current_cart_with_invalid_guest_token_is_rejected(self):
        self.create_guest_cart()

        response = self.client.get(
            "/carts/current/",
            HTTP_X_CART_TOKEN="invalid-guest-token",
        )

        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_authenticated_user_cannot_read_another_users_cart(self):
        other_cart = Cart.objects.create(
            customer=self.other_customer,
            is_active=True,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.get(f"/carts/{other_cart.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        current = self.client.get("/carts/current/")
        self.assertEqual(current.status_code, status.HTTP_200_OK)
        self.assertNotEqual(current.data["id"], str(other_cart.id))

    def test_guest_cart_id_alone_cannot_read_current_or_foreign_cart(self):
        cart_id, token = self.create_guest_cart()
        other_id, _other_token = self.create_guest_cart()

        by_id_only = self.client.get(f"/carts/{cart_id}/")
        self.assertEqual(by_id_only.status_code, status.HTTP_404_NOT_FOUND)

        foreign = self.client.get(
            f"/carts/{other_id}/",
            HTTP_X_CART_TOKEN=token,
        )
        self.assertEqual(foreign.status_code, status.HTTP_404_NOT_FOUND)


class ApplyCouponAccessAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="couponowner",
            email="couponowner@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Coupon Address",
        )
        self.other_user = User.objects.create_user(
            username="couponother",
            email="couponother@example.com",
            password="TestPass123!",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Coupon Address",
        )
        self.category = Category.objects.create(name="Coupon Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Coupon Food",
            description="Food",
            price="100.00",
        )
        self.coupon = Coupon.objects.create(
            code="SAFE10",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timedelta(days=3),
            minimum_purchase=Decimal("0.00"),
            max_usage=5,
            active=True,
        )

    def authenticated_cart(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/carts/current/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cart_id = response.data["id"]
        add = self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(add.status_code, status.HTTP_201_CREATED)
        return cart_id

    def test_authenticated_user_can_apply_coupon(self):
        cart_id = self.authenticated_cart()

        response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {"code": self.coupon.code},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["coupon_code"], "SAFE10")

    def test_guest_cannot_apply_coupon(self):
        self.client.force_authenticate(user=None)
        created = self.client.post("/carts/")
        cart_id = created.data["id"]
        token = created.data["guest_token"]
        self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 1},
            format="json",
            HTTP_X_CART_TOKEN=token,
        )

        response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {"code": self.coupon.code},
            format="json",
            HTTP_X_CART_TOKEN=token,
        )

        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertIsNone(Cart.objects.get(pk=cart_id).coupon_id)

    def test_invalid_coupon_is_rejected(self):
        cart_id = self.authenticated_cart()

        response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {"code": "NO-SUCH-COUPON"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(Cart.objects.get(pk=cart_id).coupon_id)

    def test_user_cannot_apply_coupon_to_another_users_cart(self):
        other_cart = Cart.objects.create(
            customer=self.other_customer,
            is_active=True,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/carts/{other_cart.id}/apply_coupon/",
            {"code": self.coupon.code},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIsNone(Cart.objects.get(pk=other_cart.id).coupon_id)
