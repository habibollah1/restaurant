
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, TransactionTestCase

from menu.models import Customer, Order
from payments.models import Payment
from payments.services import (
    process_callback,
    PaymentError,
    PaymentVerificationError,
)
from payments.gateways.zarinpal import (
    ZarinpalTimeoutError,
    ZarinpalConnectionError,
)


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

        mock_verify.assert_called_once_with(
            amount_toman=Decimal("500000.00"),
            authority="A100000001",
        )

        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(self.payment.ref_id, "987654321")
        self.assertIsNotNone(self.payment.verified_at)
        self.assertEqual(result["result"], "success")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_already_verified_code_101_marks_payment_as_paid(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 101,
            "ref_id": "987654321",
            "message": "Already verified",
        }

        result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(result["result"], "success")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_failed_callback_marks_payment_failed_keeps_order_unpaid(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": -51,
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
        self.assertEqual(self.payment.status, Payment.Status.FAILED)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        self.assertIsNone(self.payment.ref_id)
        self.assertTrue(self.payment.failure_message)
        self.assertEqual(result["result"], "failed")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_canceled_callback_marks_payment_canceled(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "Payment canceled by user",
        }

        result = process_callback(
            authority=self.payment.authority,
            gateway_status="NOK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(self.payment.status, Payment.Status.CANCELED)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(result["result"], "canceled")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_verify_timeout_keeps_payment_pending(
        self,
        mock_verify,
    ):
        mock_verify.side_effect = ZarinpalTimeoutError(
            "Zarinpal request timed out. Payment outcome is unknown."
        )

        with self.assertRaises(PaymentVerificationError):
            process_callback(
                authority=self.payment.authority,
                gateway_status="OK",
            )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(self.payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_verify_connection_error_keeps_payment_pending(
        self,
        mock_verify,
    ):
        mock_verify.side_effect = ZarinpalConnectionError(
            "Connection to Zarinpal was lost."
        )

        with self.assertRaises(PaymentVerificationError):
            process_callback(
                authority=self.payment.authority,
                gateway_status="OK",
            )

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.PENDING)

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
        first_verified_at = self.payment.verified_at
        first_ref_id = self.payment.ref_id

        second_result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        mock_verify.assert_called_once()
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(self.payment.ref_id, first_ref_id)
        self.assertEqual(self.payment.verified_at, first_verified_at)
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

        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(second_payment.status, Payment.Status.DUPLICATE)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(first_result["result"], "success")
        self.assertEqual(second_result["result"], "duplicate")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_late_successful_verify_recovers_failed_payment(
        self,
        mock_verify,
    ):
        self.payment.status = Payment.Status.FAILED
        self.payment.failure_message = "Earlier failure"
        self.payment.save(update_fields=["status", "failure_message"])

        mock_verify.return_value = {
            "code": 100,
            "ref_id": "555555",
            "message": "Payment successful",
        }

        result = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(result["result"], "success")
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(self.payment.ref_id, "555555")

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
        self.assertEqual(self.payment.status, Payment.Status.PENDING)


class ConcurrentCallbackTests(TransactionTestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="concurrent_payment_user",
            email="concurrent_payment@example.com",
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
            authority="A200000001",
            status=Payment.Status.PENDING,
        )

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_concurrent_callbacks_result_in_single_success(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "111222333",
            "message": "Payment successful",
        }

        results = []
        errors = []

        def run_callback():
            try:
                results.append(
                    process_callback(
                        authority=self.payment.authority,
                        gateway_status="OK",
                    )
                )
            except Exception as exc:  # noqa: BLE001 - collect for assertion
                errors.append(exc)

        from threading import Thread

        threads = [
            Thread(target=run_callback),
            Thread(target=run_callback),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.payment.refresh_from_db()
        self.order.refresh_from_db()

        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(self.payment.ref_id, "111222333")
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(results), 2)
        self.assertTrue(
            all(item["result"] == "success" for item in results)
        )
