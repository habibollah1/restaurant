
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from menu.models import Customer, Order
from payments.models import Payment


User = get_user_model()


class PaymentStatusAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="status_owner",
            email="status_owner@example.com",
            password="TestPassword123!",
        )
        self.other = User.objects.create_user(
            username="status_other",
            email="status_other@example.com",
            password="TestPassword123!",
        )
        self.owner_customer = Customer.objects.create(
            user=self.owner,
            address="Owner address",
        )
        Customer.objects.create(
            user=self.other,
            address="Other address",
        )
        self.order = Order.objects.create(
            customer=self.owner_customer,
            subtotal=Decimal("100000.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("100000.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        self.url = "/payments/status/"

    def test_requires_authentication(self):
        response = self.client.get(self.url, {"order_id": self.order.id})
        self.assertEqual(response.status_code, 401)

    def test_requires_order_id(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 400)

    def test_owner_sees_none_when_no_payment(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url, {"order_id": self.order.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order_id"], self.order.id)
        self.assertEqual(response.data["order_status"], Order.STATUS_ORDER_UNPAID)
        self.assertEqual(response.data["payment_status"], "none")
        self.assertIsNone(response.data["payment_id"])
        self.assertIsNone(response.data["amount"])
        self.assertNotIn("authority", response.data)
        self.assertNotIn("failure_message", response.data)

    def test_owner_sees_pending_payment(self):
        payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-PENDING",
            status=Payment.Status.PENDING,
        )
        self.client.force_authenticate(user=self.owner)

        response = self.client.get(self.url, {"order_id": self.order.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_status"], Payment.Status.PENDING)
        self.assertEqual(response.data["payment_id"], payment.id)
        self.assertEqual(response.data["amount"], "100000.00")
        self.assertNotIn("authority", response.data)

    def test_success_preferred_over_newer_pending(self):
        success = Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-SUCCESS",
            status=Payment.Status.SUCCESS,
            ref_id="REF-1",
        )
        Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-NEWER-PENDING",
            status=Payment.Status.PENDING,
        )
        self.order.status = Order.STATUS_ORDER_PAID
        self.order.save(update_fields=["status"])

        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url, {"order_id": self.order.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_status"], Payment.Status.SUCCESS)
        self.assertEqual(response.data["payment_id"], success.id)
        self.assertEqual(response.data["order_status"], Order.STATUS_ORDER_PAID)
        self.assertNotIn("authority", response.data)
        self.assertNotIn("ref_id", response.data)

    def test_non_owner_gets_404(self):
        self.client.force_authenticate(user=self.other)
        response = self.client.get(self.url, {"order_id": self.order.id})
        self.assertEqual(response.status_code, 404)

    def test_missing_order_gets_404(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url, {"order_id": 999999})
        self.assertEqual(response.status_code, 404)

    def test_owner_sees_failed_payment(self):
        payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-FAILED",
            status=Payment.Status.FAILED,
            failure_message="gateway raw secret",
        )
        self.client.force_authenticate(user=self.owner)

        response = self.client.get(self.url, {"order_id": self.order.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_status"], Payment.Status.FAILED)
        self.assertEqual(response.data["payment_id"], payment.id)
        self.assertEqual(response.data["amount"], "100000.00")
        self.assertNotIn("authority", response.data)
        self.assertNotIn("failure_message", response.data)
        self.assertNotIn("gateway raw secret", str(response.data))

    def test_owner_sees_canceled_payment(self):
        payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-CANCELED",
            status=Payment.Status.CANCELED,
        )
        self.client.force_authenticate(user=self.owner)

        response = self.client.get(self.url, {"order_id": self.order.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_status"], Payment.Status.CANCELED)
        self.assertEqual(response.data["payment_id"], payment.id)
        self.assertFalse(response.data["duplicate_review"])

    def test_success_stays_visible_when_a_later_payment_is_duplicate(self):
        success = Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-PAID",
            status=Payment.Status.SUCCESS,
            ref_id="REF-PAID",
        )
        Payment.objects.create(
            order=self.order,
            amount=Decimal("100000.00"),
            authority="A-STATUS-DUPLICATE",
            status=Payment.Status.DUPLICATE,
            ref_id="REF-DUP",
        )
        self.order.status = Order.STATUS_ORDER_PAID
        self.order.save(update_fields=["status"])

        self.client.force_authenticate(user=self.owner)
        response = self.client.get(self.url, {"order_id": self.order.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_status"], Payment.Status.SUCCESS)
        self.assertEqual(response.data["payment_id"], success.id)
        self.assertEqual(response.data["order_status"], Order.STATUS_ORDER_PAID)
        self.assertTrue(response.data["duplicate_review"])
        self.assertNotIn("authority", response.data)
        self.assertNotIn("ref_id", response.data)
