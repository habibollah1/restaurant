
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from menu.models import Customer, Order
from payments.models import Payment
from payments.services import (
    initiate_payment,
    PaymentError,
    PaymentInitializationInProgressError,
)
from payments.gateways.zarinpal import ZarinpalError

User = get_user_model()


class InitiatePaymentTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="init_payment_user",
            email="init_payment_user@example.com",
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

        self.callback_url = "https://example.com/payments/callback/"

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_successful_initialization_saves_authority_and_returns_url(
        self, mock_request
    ):
        mock_request.return_value = {
            "authority": "A100000001",
            "payment_url": (
                "https://sandbox.zarinpal.com/pg/StartPay/A100000001"
            ),
        }

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=self.callback_url,
        )

        payment = Payment.objects.get(order=self.order)

        mock_request.assert_called_once_with(
            amount_toman=Decimal("500000.00"),
            callback_url=self.callback_url,
            description=f"Payment for order #{self.order.id}",
        )

        self.assertEqual(payment.authority, "A100000001")
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(result["payment"].id, payment.id)
        self.assertEqual(
            result["payment_url"],
            "https://sandbox.zarinpal.com/pg/StartPay/A100000001",
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_gateway_error_marks_payment_as_failed(self, mock_request):
        mock_request.side_effect = ZarinpalError(
            "Gateway connection failed."
        )

        with self.assertRaises(PaymentError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        payment = Payment.objects.get(order=self.order)

        mock_request.assert_called_once()
        self.assertEqual(payment.status, Payment.Status.FAILED)
        self.assertIn("Gateway connection failed", payment.failure_message)

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_pending_payment_with_authority_reuses_existing_payment(
        self, mock_request
    ):
        existing_payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000002",
            status=Payment.Status.PENDING,
        )

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=self.callback_url,
        )

        mock_request.assert_not_called()

        self.assertEqual(result["payment"].id, existing_payment.id)
        self.assertEqual(
            result["payment_url"],
            "https://sandbox.zarinpal.com/pg/StartPay/A100000002",
        )

        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            1,
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_pending_payment_without_authority_raises_initialization_error(
        self, mock_request
    ):
        Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority=None,
            status=Payment.Status.PENDING,
        )

        with self.assertRaises(PaymentInitializationInProgressError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        mock_request.assert_not_called()

        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            1,
        )
