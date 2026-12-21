from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient
from unittest.mock import patch

from menu.models import Cart, Category, Coupon, CouponUsage, Customer, Food, Order, OrderItem

User = get_user_model()


class CheckoutWorkflowAPITest(TestCase):
    """Real end-to-end checkout scenarios through public API endpoints."""

    def setUp(self):
        self.client = APIClient()

    def _authenticate(self, username):
        """
        Checkout needs an authenticated customer, not the registration endpoint.

        Creating the user directly avoids the shared register throttle
        (5/hour), which otherwise fails later tests in this class.
        """
        user = User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="StrongPass123!",
            first_name="Checkout",
            last_name="User",
        )
        Customer.objects.create(user=user, address="Tehran, Iran")
        self.client.force_authenticate(user=user)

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

    def test_atomic_order_rolls_back_when_order_item_bulk_create_fails(self):
        username = "atomicfallback1"
        self._authenticate(username)

        category = Category.objects.create(
            name="Atomic Failure Category 1",
            description="Atomic failure category 1",
        )
        food = Food.objects.create(
            category=category,
            name="Atomic Failure Food 1",
            description="Atomic failure food 1",
            price=Decimal("100.00"),
            discount_percent=Decimal("0.00"),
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
        self.assertEqual(add_item_response.status_code, status.HTTP_201_CREATED)

        with override_settings(DEBUG=False):
            with patch.object(
                OrderItem.objects,
                "bulk_create",
                side_effect=RuntimeError("simulated OrderItem bulk_create failure"),
            ):
                response = self.client.post(
                    "/orders/",
                    {
                        "cart_id": cart_id,
                    },
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.json()["detail"], "A server error occurred.")
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.assertEqual(CouponUsage.objects.count(), 0)

        cart = Cart.objects.get(id=cart_id)
        self.assertTrue(cart.is_active)
        self.assertEqual(cart.items.count(), 1)
        self.assertIsNone(cart.coupon)

    def test_atomic_order_rolls_back_when_coupon_usage_creation_fails(self):
        username = "atomiccouponfailure"
        self._authenticate(username)

        category = Category.objects.create(
            name="Atomic Coupon Failure Category",
            description="Atomic coupon failure category",
        )
        food = Food.objects.create(
            category=category,
            name="Atomic Coupon Failure Food",
            description="Atomic coupon failure food",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )
        coupon = Coupon.objects.create(
            code="ATOMICCOUPON10",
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

        food_item_response = self.client.post(
            f"/carts/{cart_id}/items/",
            {
                "food": food.id,
                "quantity": 2,
            },
            format="json",
        )
        self.assertEqual(food_item_response.status_code, status.HTTP_201_CREATED)

        apply_coupon_response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {
                "code": coupon.code,
            },
            format="json",
        )
        self.assertEqual(apply_coupon_response.status_code, status.HTTP_200_OK)

        with override_settings(DEBUG=False):
            with patch.object(
                CouponUsage.objects,
                "create",
                side_effect=RuntimeError("simulated CouponUsage failure"),
            ):
                response = self.client.post(
                    "/orders/",
                    {
                        "cart_id": cart_id,
                    },
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.json()["detail"], "A server error occurred.")
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.assertEqual(CouponUsage.objects.count(), 0)
        self.assertFalse(
            CouponUsage.objects.filter(
                coupon=coupon,
                status=CouponUsage.Status.CONSUMED,
            ).exists()
        )

        cart = Cart.objects.get(id=cart_id)
        self.assertTrue(cart.is_active)
        self.assertEqual(cart.items.count(), 1)
        self.assertEqual(cart.coupon, coupon)

        retry_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(retry_response.status_code, status.HTTP_201_CREATED)

        self.assertEqual(Order.objects.count(), 1)
        created_order = Order.objects.get(id=retry_response.data["id"])
        self.assertEqual(created_order.coupon, coupon)
        self.assertEqual(created_order.total_price, Decimal("144.00"))

        retry_cart = Cart.objects.get(id=cart_id)
        self.assertFalse(retry_cart.is_active)

    def test_atomic_order_rolls_back_when_cart_closing_fails(self):
        username = "atomicclosingfailure"
        self._authenticate(username)

        category = Category.objects.create(
            name="Atomic Closing Failure Category",
            description="Atomic closing failure category",
        )
        food = Food.objects.create(
            category=category,
            name="Atomic Closing Failure Food",
            description="Atomic closing failure food",
            price=Decimal("100.00"),
            discount_percent=Decimal("0.00"),
        )

        cart_response = self.client.get("/carts/current/")
        self.assertEqual(cart_response.status_code, status.HTTP_200_OK)
        cart_id = cart_response.data["id"]

        add_item_response = self.client.post(
            f"/carts/{cart_id}/items/",
            {
                "food": food.id,
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(add_item_response.status_code, status.HTTP_201_CREATED)

        with override_settings(DEBUG=False):
            with patch.object(
                Cart,
                "save",
                side_effect=RuntimeError("simulated cart closing failure"),
            ):
                response = self.client.post(
                    "/orders/",
                    {
                        "cart_id": cart_id,
                    },
                    format="json",
                )

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.json()["detail"], "A server error occurred.")
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)
        self.assertEqual(CouponUsage.objects.count(), 0)

        cart = Cart.objects.get(id=cart_id)
        self.assertTrue(cart.is_active)
        self.assertEqual(cart.items.count(), 1)
        self.assertIsNone(cart.coupon)

        retry_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(retry_response.status_code, status.HTTP_201_CREATED)

        self.assertEqual(Order.objects.count(), 1)
        retry_cart = Cart.objects.get(id=cart_id)
        self.assertFalse(retry_cart.is_active)


    def test_edge_order_price_uses_food_final_price_current_at_checkout(self):
        username = "edgecurrentfoodprice"
        self._authenticate(username)

        category = Category.objects.create(
            name="Edge Current Price Category",
            description="Edge current price category",
        )
        food = Food.objects.create(
            category=category,
            name="Edge Current Price Food",
            description="Edge current price food",
            price=Decimal("100.00"),
            discount_percent=Decimal("10.00"),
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
        self.assertEqual(add_item_response.status_code, status.HTTP_201_CREATED)

        food.price = Decimal("200.00")
        food.discount_percent = Decimal("15.00")
        food.save()
        food.refresh_from_db()

        order_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(order_response.status_code, status.HTTP_201_CREATED)

        order = Order.objects.get(id=order_response.data["id"])
        order_item = order.items.get()

        self.assertEqual(order.subtotal, Decimal("340.00"))
        self.assertEqual(order.total_price, Decimal("340.00"))
        self.assertEqual(order_item.price, food.final_price)
        self.assertEqual(food.final_price, Decimal("170.00"))

    def test_edge_order_rejects_coupon_deactivated_after_apply(self):
        username = "edgedeactivatedcoupon"
        self._authenticate(username)

        category = Category.objects.create(
            name="Edge Coupon Category",
            description="Edge coupon category",
        )
        food = Food.objects.create(
            category=category,
            name="Edge Coupon Food",
            description="Edge coupon food",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )
        coupon = Coupon.objects.create(
            code="EDGEINACTIVE",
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
        self.assertEqual(add_item_response.status_code, status.HTTP_201_CREATED)

        apply_coupon_response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {
                "code": coupon.code,
            },
            format="json",
        )
        self.assertEqual(apply_coupon_response.status_code, status.HTTP_200_OK)

        coupon.active = False
        coupon.save()

        failed_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(failed_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(
            CouponUsage.objects.filter(order__isnull=False).count(),
            0,
        )

        cart = Cart.objects.get(id=cart_id)
        self.assertTrue(cart.is_active)

        coupon.active = True
        coupon.save()

        retry_response = self.client.post(
            "/orders/",
            {
                "cart_id": cart_id,
            },
            format="json",
        )
        self.assertEqual(retry_response.status_code, status.HTTP_201_CREATED)

        created_order = Order.objects.get(id=retry_response.data["id"])
        self.assertEqual(created_order.total_price, Decimal("144.00"))

        checkout_usage = CouponUsage.objects.get(
            coupon=coupon,
            customer=Customer.objects.get(user__username=username),
        )
        self.assertEqual(checkout_usage.order, created_order)

        cart.refresh_from_db()
        self.assertFalse(cart.is_active)
