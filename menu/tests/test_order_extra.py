from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase

from rest_framework import status
from rest_framework.test import APIClient

from menu.models import (
    Category,
    Customer,
    Food,
    Order,
    OrderItem,
)


class OrderExtraAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()

        User = get_user_model()

        self.user = User.objects.create_user(
            username="orderextrauser",
            email="orderextra@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Test Address",
        )

        self.other_user = User.objects.create_user(
            username="orderextraother",
            email="orderextraother@example.com",
            password="TestPass123!",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )

        self.category = Category.objects.create(
            name="Order Extra Category",
            description="Category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Extra Food",
            description="Food",
            price="100.00",
        )
        self.other_food = Food.objects.create(
            category=self.category,
            name="Second Extra Food",
            description="Food",
            price="150.00",
        )

        self.admin = User.objects.create_superuser(
            username="orderextraadmin",
            email="orderextraadmin@example.com",
            password="AdminPass123!",
        )

    def test_admin_can_list_all_orders(self):
        order1 = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            total_price=Decimal("100.00"),
        )
        order2 = Order.objects.create(
            customer=self.other_customer,
            subtotal=Decimal("200.00"),
            total_price=Decimal("200.00"),
        )

        self.client.force_authenticate(user=self.admin)
        response = self.client.get("/orders/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = {order["id"] for order in response.data}
        self.assertIn(order1.id, returned_ids)
        self.assertIn(order2.id, returned_ids)
        self.assertEqual(len(returned_ids), 2)

    def test_admin_can_retrieve_another_users_order(self):
        order = Order.objects.create(
            customer=self.other_customer,
            subtotal=Decimal("200.00"),
            total_price=Decimal(" 200.00"),
        )

        self.client.force_authenticate(user=self.admin)
        response = self.client.get(f"/orders/{order.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], order.id)

    def test_unauthenticated_user_cannot_list_orders(self):
        response = self.client.get("/orders/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_user_cannot_retrieve_order(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            total_price=Decimal("100.00"),
        )

        response = self.client.get(f"/orders/{order.id}/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_cannot_update_order_with_invalid_status(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            total_price=Decimal("100.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            f"/orders/{order.id}/",
            {"status": "X"},
            format="json",
        )

        # Direct PATCH is fully disabled; invalid payloads still get 400.
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)

    def test_cannot_create_order_twice_from_same_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/carts/current/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cart_id = response.data["id"]

        response = self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_order_from_cart_with_multiple_foods_has_all_items(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/carts/current/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cart_id = response.data["id"]

        response = self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.other_food.id, "quantity": 2},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.post(
            "/orders/",
            {"cart_id": cart_id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        order = Order.objects.get(id=response.data["id"])

        self.assertEqual(order.items.count(), 2)
        self.assertEqual(order.subtotal, Decimal("400.00"))

        item_totals = sorted(
            item.quantity * item.price
            for item in order.items.all()
        )
        self.assertEqual(
            item_totals,
            [Decimal("100.00"), Decimal("300.00")],
        )


class OrderItemExtraAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()

        User = get_user_model()

        self.user = User.objects.create_user(
            username="orderitemextra",
            email="orderitemextra@example.com",
            password="TestPass123!",
        )
        self.other_user = User.objects.create_user(
            username="orderitemextraother",
            email="orderitemextraother@example.com",
            password="TestPass123!",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Test Address",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )

        self.category = Category.objects.create(
            name="Order Item Extra Category",
            description="Category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Order Item Extra Food",
            description="Food",
            price="100.00",
        )

        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("200.00"),
            total_price=Decimal("200.00"),
        )
        self.order_item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=Decimal("100.00"),
        )

        self.other_order = Order.objects.create(
            customer=self.other_customer,
            subtotal=Decimal("100.00"),
            total_price=Decimal("100.00"),
        )
        self.other_order_item = OrderItem.objects.create(
            order=self.other_order,
            food=self.food,
            quantity=1,
            price=Decimal("100.00"),
        )

        self.admin = User.objects.create_superuser(
            username="orderitemextraadmin",
            email="orderitemextraadmin@example.com",
            password="AdminPass123!",
        )

    def test_user_can_retrieve_own_order_item(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f"/orders/{self.order.id}/items/{self.order_item.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.order_item.id)
        self.assertEqual(response.data["quantity"], 2)
        self.assertEqual(
            Decimal(str(response.data["price"])),
            Decimal("100.00"),
        )
        self.assertEqual(
            Decimal(str(response.data["item_total"])),
            Decimal("200.00"),
        )

    def test_admin_can_retrieve_another_users_order_item(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            f"/orders/{self.other_order.id}/"
            f"items/{self.other_order_item.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["id"],
            self.other_order_item.id,
        )

    def test_unauthenticated_user_cannot_list_order_items(self):
        response = self.client.get(
            f"/orders/{self.order.id}/items/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_order_item_url_from_another_order_returns_404(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f"/orders/{self.order.id}/"
            f"items/{self.other_order_item.id}/",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
