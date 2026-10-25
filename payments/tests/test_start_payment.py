
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from menu.models import Customer, Order
from payments.models import Payment
from payments.services import (
    start_payment,
    OrderAccessDeniedError,
    OrderNotPayableError,
    PaymentAlreadyCompletedError,
)

User = get_user_model()


class StartPaymentTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="payment_user",
            email="payment_user@example.com",
            password="TestPassword123!",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Test Address",
        )

        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("500000.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("500000.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

        self.other_user = User.objects.create_user(
            username="other_payment_user",
            email="other_payment_user@example.com",
            password="TestPassword123!",
        )

        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )

        self.other_order = Order.objects.create(
            customer=self.other_customer,
            subtotal=Decimal("300000.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("300000.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

    def test_user_can_start_payment_for_own_order(self):
        payment, created = start_payment(
            order_id=self.order.id,
            user=self.user,
        )

        self.assertTrue(created)
        self.assertEqual(payment.order, self.order)
        self.assertEqual(payment.amount, Decimal("500000.00"))
        self.assertEqual(payment.status, Payment.Status.PENDING)

    def test_user_cannot_start_payment_for_another_users_order(self):
        with self.assertRaises(OrderAccessDeniedError):
            start_payment(
                order_id=self.other_order.id,
                user=self.user,
            )

        self.assertEqual(
            Payment.objects.filter(order=self.other_order).count(),
            0,
        )

    def test_paid_order_cannot_start_payment(self):
        self.order.status = Order.STATUS_ORDER_PAID
        self.order.save(update_fields=["status"])

        with self.assertRaises(PaymentAlreadyCompletedError):
            start_payment(
                order_id=self.order.id,
                user=self.user,
            )

        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            0,
        )

    def test_canceled_order_cannot_start_payment(self):
        self.order.status = Order.STATUS_ORDER_CANCELED
        self.order.save(update_fields=["status"])

        with self.assertRaises(OrderNotPayableError):
            start_payment(
                order_id=self.order.id,
                user=self.user,
            )

        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            0,
        )

    def test_existing_pending_payment_is_reused(self):
        existing_payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority=None,
            status=Payment.Status.PENDING,
        )

        payment, created = start_payment(
            order_id=self.order.id,
            user=self.user,
        )

        self.assertFalse(created)
        self.assertEqual(payment.id, existing_payment.id)
        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            1,
        )
