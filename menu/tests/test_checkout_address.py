from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Cart, CartItem, Category, Coupon, CouponUsage, Customer, Food, Order


User = get_user_model()


class CheckoutAddressValidationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="address-checkout",
            email="address-checkout@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Valiasr",
        )
        self.category = Category.objects.create(name="Address Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Address Food",
            price=Decimal("100.00"),
        )
        self.client.force_authenticate(user=self.user)

    def _cart_with_item(self, coupon=None):
        response = self.client.get("/carts/current/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cart_id = response.data["id"]
        add = self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(add.status_code, status.HTTP_201_CREATED)
        if coupon is not None:
            cart = Cart.objects.get(pk=cart_id)
            cart.coupon = coupon
            cart.save(update_fields=["coupon"])
        return cart_id

    def test_checkout_with_valid_address_succeeds(self):
        cart_id = self._cart_with_item()
        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.filter(customer=self.customer).count(), 1)

    def test_checkout_without_address_is_rejected(self):
        self.customer.address = ""
        self.customer.save(update_fields=["address"])
        cart_id = self._cart_with_item()

        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("address", response.data)
        self.assertIn("آدرس", str(response.data["address"]))
        self.assertFalse(Order.objects.filter(customer=self.customer).exists())
        self.assertTrue(Cart.objects.get(pk=cart_id).is_active)

    def test_checkout_with_whitespace_address_is_rejected(self):
        self.customer.address = "   "
        self.customer.save(update_fields=["address"])
        cart_id = self._cart_with_item()

        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("address", response.data)
        self.assertFalse(Order.objects.filter(customer=self.customer).exists())

    def test_failed_address_validation_does_not_reserve_coupon(self):
        coupon = Coupon.objects.create(
            code="ADDRCOUPON",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
            minimum_purchase=Decimal("0.00"),
            max_usage=5,
            active=True,
        )
        self.customer.address = ""
        self.customer.save(update_fields=["address"])
        cart_id = self._cart_with_item(coupon=coupon)

        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Order.objects.exists())
        self.assertFalse(CouponUsage.objects.filter(coupon=coupon).exists())
        cart = Cart.objects.get(pk=cart_id)
        self.assertTrue(cart.is_active)
        self.assertEqual(cart.coupon_id, coupon.id)
        self.assertTrue(CartItem.objects.filter(cart=cart).exists())

    def test_guest_cannot_checkout(self):
        guest = APIClient()
        response = guest.post("/orders/", {"cart_id": "00000000-0000-0000-0000-000000000001"}, format="json")
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
