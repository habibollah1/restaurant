
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from menu.models import Customer, Order
from payments.models import Payment
from payments.services import process_callback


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
        # Simulate unsuccessful verification by Zarinpal.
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

        # Gateway verification must be called.
        mock_verify.assert_called_once()

        # Payment must become FAILED.
        self.assertEqual(
            self.payment.status,
            Payment.Status.FAILED,
        )

        # Order must remain UNPAID.
        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_UNPAID,
        )

        # No reference ID should be recorded.
        self.assertIsNone(self.payment.ref_id)

        # Failure reason should be recorded.
        self.assertTrue(self.payment.failure_message)

        # Service result must indicate failure.
        self.assertEqual(
            result["result"],
            "failed",
        )
    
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

        # First callback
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

        # Second callback for the same payment
        second_result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        # Gateway must be verified only once.
        mock_verify.assert_called_once()

        # Payment must remain successful.
        self.assertEqual(
            self.payment.status,
            Payment.Status.SUCCESS,
        )

        # Order must remain paid.
        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_PAID,
        )

        # Existing gateway reference must not change.
        self.assertEqual(
            self.payment.ref_id,
            first_ref_id,
        )

        # Original verification timestamp must remain unchanged.
        self.assertEqual(
            self.payment.verified_at,
            first_verified_at,
        )

        self.assertEqual(
            first_result["result"],
            "success",
        )

        self.assertEqual(
            second_result["result"],
            "success",
        )
    
    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_second_successful_payment_becomes_duplicate(
        self,
        mock_verify,
    ):
        # Create a second pending payment for the same order.
        second_payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000002",
            status=Payment.Status.PENDING,
        )

        # Simulate two successful gateway verifications.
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

        # First payment callback.
        first_result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        # Second payment callback.
        second_result = process_callback(
            authority=second_payment.authority,
            gateway_status="OK",
        )

        # Refresh all objects from database.
        self.payment.refresh_from_db()
        second_payment.refresh_from_db()
        self.order.refresh_from_db()

        # Both attempts must be verified by the gateway.
        self.assertEqual(mock_verify.call_count, 2)

        # First payment must be successful.
        self.assertEqual(
            self.payment.status,
            Payment.Status.SUCCESS,
        )

        self.assertEqual(
            self.payment.ref_id,
            "987654321",
        )

        # Second payment must be marked as duplicate.
        self.assertEqual(
            second_payment.status,
            Payment.Status.DUPLICATE,
        )

        self.assertEqual(
            second_payment.ref_id,
            "987654322",
        )

        self.assertTrue(second_payment.failure_message)

        # Order must remain paid.
        self.assertEqual(
            self.order.status,
            Order.STATUS_ORDER_PAID,
        )

        # Exactly one successful payment must exist.
        successful_payments = Payment.objects.filter(
            order=self.order,
            status=Payment.Status.SUCCESS,
        ).count()

        self.assertEqual(successful_payments, 1)

        # Check service results.
        self.assertEqual(first_result["result"], "success")
        self.assertEqual(second_result["result"], "duplicate")

