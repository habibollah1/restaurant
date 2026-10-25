
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from menu.models import Customer, Order
from payments.models import Payment
from payments.services import process_callback, PaymentError


User = get_user_model()


class PaymentCallbackTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="payment_test",
            email="payment_test@example.com",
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

        self.payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000001",
            status=Payment.Status.PENDING,
        )

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_successful_callback_marks_payment_and_order_as_paid(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "987654321",
            "message": "Payment successful",
        }

        result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        mock_verify.assert_called_once()

        self.assertEqual(
            self.payment.status,
            Payment.Status.SUCCESS,
        )

        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_PAID,
        )

        self.assertEqual(
            self.payment.ref_id,
            "987654321",
        )

        self.assertIsNotNone(self.payment.verified_at)

        self.assertEqual(result["result"], "success")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_failed_callback_keeps_order_unpaid(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": -1,
            "ref_id": None,
            "message": "Payment verification failed",
        }

        result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        mock_verify.assert_called_once()

        self.assertEqual(
            self.payment.status,
            Payment.Status.FAILED,
        )

        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_UNPAID,
        )

        self.assertIsNone(self.payment.ref_id)
        self.assertTrue(self.payment.failure_message)
        self.assertEqual(result["result"], "failed")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_repeated_successful_callback_does_not_process_payment_again(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "987654321",
            "message": "Payment successful",
        }

        first_result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        first_verified_at = self.payment.verified_at
        first_ref_id = self.payment.ref_id

        self.assertEqual(
            self.payment.status,
            Payment.Status.SUCCESS,
        )

        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_PAID,
        )

        second_result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        mock_verify.assert_called_once()

        self.assertEqual(
            self.payment.status,
            Payment.Status.SUCCESS,
        )

        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_PAID,
        )

        self.assertEqual(self.payment.ref_id, first_ref_id)
        self.assertEqual(
            self.payment.verified_at,
            first_verified_at,
        )

        self.assertEqual(first_result["result"], "success")
        self.assertEqual(second_result["result"], "success")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_second_successful_payment_becomes_duplicate(
        self,
        mock_verify,
    ):
        second_payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000002",
            status=Payment.Status.PENDING,
        )

        mock_verify.side_effect = [
            {
                "code": 100,
                "ref_id": "987654321",
                "message": "Payment successful",
            },
            {
                "code": 100,
                "ref_id": "987654322",
                "message": "Payment successful",
            },
        ]

        first_result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        second_result = process_callback(
            authority=second_payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        second_payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(mock_verify.call_count, 2)

        self.assertEqual(
            self.payment.status,
            Payment.Status.SUCCESS,
        )

        self.assertEqual(
            self.payment.ref_id,
            "987654321",
        )

        self.assertEqual(
            second_payment.status,
            Payment.Status.DUPLICATE,
        )

        self.assertEqual(
            second_payment.ref_id,
            "987654322",
        )

        self.assertTrue(second_payment.failure_message)

        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_PAID,
        )

        successful_payments = Payment.objects.filter(
            order=self.order,
            status=Payment.Status.SUCCESS,
        ).count()

        self.assertEqual(successful_payments, 1)

        self.assertEqual(first_result["result"], "success")
        self.assertEqual(second_result["result"], "duplicate")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_invalid_gateway_status_is_rejected(
        self,
        mock_verify,
    ):
        with self.assertRaises(PaymentError):
            process_callback(
                authority=self.payment.authority,
                gateway_status="INVALID",
            )

        mock_verify.assert_not_called()

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(
            self.payment.status,
            Payment.Status.PENDING,
        )

        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_UNPAID,
        )
