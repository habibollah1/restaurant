from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Cart, Category, Coupon, CouponUsage, Customer, Food, Order, OrderItem

User = get_user_model()


class CheckoutWorkflowAPITest(TestCase):
    """Real end-to-end checkout scenarios through public API endpoints."""

    def setUp(self):
        self.client = APIClient()

    @staticmethod
    def _registration_payload(username):
        return {
            "username": username,
            "email": f"{username}@example.com",
            "password": "StrongPass123!",
            "first_name": "Checkout",
            "last_name": "User",
            "address": "Tehran, Iran",
        }

    def _authenticate(self, username):
        registration_response = self.client.post(
            "/auth/users/",
            self._registration_payload(username),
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

        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {token_response.data['access']}"
        )

    def test_end_to_end_checkout_without_coupon(self):
        username = "checkoutworkflowwithoutcoupon"
        self._authenticate(username)

        category = Category.objects.create(
            name="Workflow Pizza",
            description="Workflow pizza category",
        )
        food = Food.objects.create(
            category=category,
            name="Workflow Pizza",
            description="Workflow pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("10.00"),
        )

        foods_response = self.client.get("/foods/")
        self.assertEqual(foods_response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(foods_response.data["count"], 1)
        self.assertTrue(
            any(
                item["name"] == "Workflow Pizza"
                for item in foods_response.data["results"]
            )
        )

        cart_response = self.client.get("/carts/current/")
        self.assertEqual(cart_response.status_code, status.HTTP_200_OK)
        cart_id = cart_response.data["id"]

        add_item_response = self.client.post(
            f"/carts/{cart_id}/items/",
            {
                "food": food.id,
                "quantity": 2,
            },
            format="json",
        )
        self.assertEqual(
            add_item_response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(add_item_response.data["quantity"], 2)

        order_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(order_response.status_code, status.HTTP_201_CREATED)

        order_id = order_response.data["id"]
        order = Order.objects.get(id=order_id)

        self.assertEqual(order.items.count(), 1)
        order_item = order.items.get()
        self.assertEqual(order_item.food_id, food.id)
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.price, food.final_price)

        self.assertEqual(order.subtotal, Decimal("180.00"))
        self.assertEqual(order.discount_amount, Decimal("0.00"))
        self.assertEqual(order.total_price, Decimal("180.00"))
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertIsNone(order.coupon)

        cart = Cart.objects.get(id=cart_id)
        self.assertFalse(cart.is_active)

        orders_response = self.client.get("/orders/")
        self.assertEqual(orders_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(orders_response.data), 1)
        self.assertEqual(orders_response.data[0]["id"], order_id)

        detail_response = self.client.get(f"/orders/{order_id}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["id"], order_id)
        self.assertEqual(len(detail_response.data["items"]), 1)
        self.assertEqual(
            Decimal(str(detail_response.data["subtotal"])),
            Decimal("180.00"),
        )
        self.assertEqual(
            Decimal(str(detail_response.data["total_price"])),
            Decimal("180.00"),
        )

    def test_end_to_end_checkout_with_coupon(self):
        username = "checkoutworkflowwithcoupon"
        self._authenticate(username)

        category = Category.objects.create(
            name="Workflow Coupon Category",
            description="Workflow coupon category",
        )
        food = Food.objects.create(
            category=category,
            name="Workflow Coupon Food",
            description="Workflow coupon food",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )
        coupon = Coupon.objects.create(
            code="WORKFLOW10",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal("0.00"),
            max_usage=0,
            active=True,
        )

        cart_response = self.client.get("/carts/current/")
        self.assertEqual(cart_response.status_code, status.HTTP_200_OK)
        cart_id = cart_response.data["id"]

        add_item_response = self.client.post(
            f"/carts/{cart_id}/items/",
            {
                "food": food.id,
                "quantity": 2,
            },
            format="json",
        )
        self.assertEqual(
            add_item_response.status_code,
            status.HTTP_201_CREATED,
        )

        apply_coupon_response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {
                "code": coupon.code,
            },
            format="json",
        )
        self.assertEqual(
            apply_coupon_response.status_code,
            status.HTTP_200_OK,
        )

        updated_cart = Cart.objects.get(id=cart_id)
        self.assertEqual(updated_cart.coupon, coupon)

        order_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(order_response.status_code, status.HTTP_201_CREATED)

        order_id = order_response.data["id"]
        order = Order.objects.get(id=order_id)

        self.assertEqual(order.subtotal, Decimal("160.00"))
        self.assertEqual(order.discount_amount, Decimal("16.00"))
        self.assertEqual(order.total_price, Decimal("144.00"))
        self.assertEqual(order.coupon, coupon)
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)

        order_items = list(order.items.all())
        self.assertEqual(len(order_items), 1)
        self.assertEqual(order_items[0].food_id, food.id)
        self.assertEqual(order_items[0].quantity, 2)
        self.assertEqual(order_items[0].price, food.final_price)

        customer = Customer.objects.get(user__username=username)
        usage = CouponUsage.objects.get(
            coupon=coupon,
            customer=customer,
        )
        self.assertEqual(usage.order, order)

        cart = Cart.objects.get(id=cart_id)
        self.assertFalse(cart.is_active)
        self.assertEqual(cart.coupon, coupon)

        self.assertEqual(
            Decimal(str(order_response.data["total_price"])),
            Decimal("144.00"),
        )
