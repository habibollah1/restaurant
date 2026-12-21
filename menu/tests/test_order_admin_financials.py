from decimal import Decimal

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from menu.admin import OrderAdmin, OrderItemAdmin, OrderItemInline
from menu.models import Category, Customer, Food, Order, OrderItem
from payments.admin import PaymentAdmin
from payments.models import Payment


User = get_user_model()


class OrderAdminFinancialReadonlyTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username="finance-admin",
            email="finance-admin@example.com",
            password="AdminPass123!",
        )
        self.owner = User.objects.create_user(
            username="finance-owner",
            email="finance-owner@example.com",
            password="OwnerPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.owner,
            address="Admin Finance Address",
        )
        self.other_customer = Customer.objects.create(
            user=User.objects.create_user(
                username="finance-other",
                email="finance-other@example.com",
                password="OwnerPass123!",
            ),
            address="Other Address",
        )
        self.category = Category.objects.create(name="Admin Finance Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Admin Finance Food",
            price=Decimal("100.00"),
        )
        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("200.00"),
            discount_amount=Decimal("20.00"),
            total_price=Decimal("180.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        self.item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=Decimal("100.00"),
        )
        self.client = Client()
        self.client.force_login(self.admin_user)
        self.site = AdminSite()

    def test_order_financial_fields_are_readonly(self):
        model_admin = OrderAdmin(Order, self.site)
        readonly = model_admin.get_readonly_fields(None, self.order)
        for field in (
            "status",
            "subtotal",
            "discount_amount",
            "total_price",
            "coupon",
        ):
            self.assertIn(field, readonly)
        self.assertNotIn("customer", readonly)

    def test_order_item_price_and_quantity_are_readonly(self):
        model_admin = OrderItemAdmin(OrderItem, self.site)
        readonly = model_admin.get_readonly_fields(None, self.item)
        self.assertIn("price", readonly)
        self.assertIn("quantity", readonly)
        self.assertFalse(model_admin.has_add_permission(None))
        self.assertFalse(model_admin.has_delete_permission(None, self.item))

        inline = OrderItemInline(Order, self.site)
        inline_readonly = inline.get_readonly_fields(None, self.order)
        self.assertIn("price", inline_readonly)
        self.assertIn("quantity", inline_readonly)
        self.assertFalse(inline.has_add_permission(None, self.order))
        self.assertFalse(inline.can_delete)

    def test_payment_financial_fields_remain_readonly(self):
        payment = Payment.objects.create(
            order=self.order,
            amount=self.order.total_price,
            authority="A-ADMIN-PAY",
            status=Payment.Status.PENDING,
        )
        model_admin = PaymentAdmin(Payment, self.site)
        readonly = model_admin.get_readonly_fields(None, payment)
        for field in ("amount", "authority", "ref_id", "status", "order"):
            self.assertIn(field, readonly)
        self.assertFalse(model_admin.has_add_permission(None))
        self.assertFalse(model_admin.has_delete_permission(None, payment))

    def test_admin_cannot_change_order_amounts_but_can_change_customer(self):
        url = reverse("admin:menu_order_change", args=[self.order.pk])
        response = self.client.post(
            url,
            {
                "customer": self.other_customer.pk,
                "status": Order.STATUS_ORDER_PAID,
                "subtotal": "1.00",
                "discount_amount": "0.00",
                "total_price": "1.00",
                "items-TOTAL_FORMS": "1",
                "items-INITIAL_FORMS": "1",
                "items-MIN_NUM_FORMS": "0",
                "items-MAX_NUM_FORMS": "1000",
                "items-0-id": self.item.pk,
                "items-0-order": self.order.pk,
                "items-0-food": self.food.pk,
                "items-0-quantity": "9",
                "items-0-price": "1.00",
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)

        self.order.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(self.order.customer_id, self.other_customer.pk)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(self.order.subtotal, Decimal("200.00"))
        self.assertEqual(self.order.discount_amount, Decimal("20.00"))
        self.assertEqual(self.order.total_price, Decimal("180.00"))
        self.assertEqual(self.item.quantity, 2)
        self.assertEqual(self.item.price, Decimal("100.00"))

    def test_admin_cannot_change_payment_amount_or_authority(self):
        payment = Payment.objects.create(
            order=self.order,
            amount=self.order.total_price,
            authority="A-ADMIN-LOCK",
            ref_id="REF-LOCK",
            status=Payment.Status.PENDING,
        )
        url = reverse("admin:payments_payment_change", args=[payment.pk])
        response = self.client.post(
            url,
            {
                "order": self.order.pk,
                "amount": "1.00",
                "gateway": Payment.Gateway.ZARINPAL,
                "authority": "A-TAMPERED",
                "ref_id": "REF-TAMPERED",
                "status": Payment.Status.SUCCESS,
                "failure_message": "tampered",
                "_save": "Save",
            },
        )
        self.assertIn(response.status_code, (200, 302))

        payment.refresh_from_db()
        self.assertEqual(payment.amount, Decimal("180.00"))
        self.assertEqual(payment.authority, "A-ADMIN-LOCK")
        self.assertEqual(payment.ref_id, "REF-LOCK")
        self.assertEqual(payment.status, Payment.Status.PENDING)
