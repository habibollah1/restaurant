
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework.test import APIClient

from payments.services import (
    PaymentError,
    OrderNotFoundError,
    OrderAccessDeniedError,
    PaymentNotFoundError,
    PaymentVerificationError,
)


class StartPaymentAPITests(SimpleTestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = SimpleNamespace(
            id=7,
            pk=7,
            is_authenticated=True,
        )
        self.client.force_authenticate(user=self.user)
        self.url = "/payments/start/"

    @staticmethod
    def make_payment():
        return SimpleNamespace(
            id=42,
            order_id=125,
            amount=Decimal("250000"),
            status="PENDING",
            ref_id=None,
        )

    def test_start_payment_requires_authentication(self):
        client = APIClient()

        response = client.post(
            self.url,
            {"order_id": 125},
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    @patch("payments.views.initiate_payment")
    def test_start_payment_requires_order_id(self, mock_initiate):
        response = self.client.post(
            self.url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        mock_initiate.assert_not_called()

    @patch("payments.views.initiate_payment")
    def test_start_payment_rejects_invalid_order_id(
        self,
        mock_initiate,
    ):
        response = self.client.post(
            self.url,
            {"order_id": "invalid"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        mock_initiate.assert_not_called()

    @patch("payments.views.initiate_payment")
    def test_start_payment_returns_payment_url(
        self,
        mock_initiate,
    ):
        payment = self.make_payment()

        mock_initiate.return_value = {
            "payment": payment,
            "payment_url": "https://example.com/pay",
        }

        response = self.client.post(
            self.url,
            {"order_id": 125},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_id"], 42)
        self.assertEqual(response.data["order_id"], 125)
        self.assertEqual(response.data["amount"], "250000")
        self.assertEqual(response.data["status"], "PENDING")
        self.assertEqual(
            response.data["payment_url"],
            "https://example.com/pay",
        )

        mock_initiate.assert_called_once()

        kwargs = mock_initiate.call_args.kwargs
        self.assertEqual(kwargs["order_id"], 125)
        self.assertEqual(kwargs["user"], self.user)
        self.assertEqual(
            kwargs["callback_url"],
            "http://testserver/payments/callback/",
        )

    @patch("payments.views.initiate_payment")
    def test_start_payment_returns_404_for_missing_order(
        self,
        mock_initiate,
    ):
        mock_initiate.side_effect = OrderNotFoundError(
            "Order not found."
        )

        response = self.client.post(
            self.url,
            {"order_id": 999},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    @patch("payments.views.initiate_payment")
    def test_start_payment_returns_403_for_another_users_order(
        self,
        mock_initiate,
    ):
        mock_initiate.side_effect = OrderAccessDeniedError(
            "You do not have access to this order."
        )

        response = self.client.post(
            self.url,
            {"order_id": 125},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    @patch("payments.views.initiate_payment")
    def test_start_payment_returns_400_for_payment_error(
        self,
        mock_initiate,
    ):
        mock_initiate.side_effect = PaymentError(
            "Payment cannot be started."
        )

        response = self.client.post(
            self.url,
            {"order_id": 125},
            format="json",
        )

        self.assertEqual(response.status_code, 400)


class PaymentCallbackAPITests(SimpleTestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/payments/callback/"

    @staticmethod
    def make_payment():
        return SimpleNamespace(
            id=42,
            order_id=125,
            status="SUCCESS",
            ref_id="987654321",
        )

    @patch("payments.views.process_callback")
    def test_callback_requires_authority_and_status(
        self,
        mock_callback,
    ):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 400)
        mock_callback.assert_not_called()

    @patch("payments.views.process_callback")
    def test_callback_processes_successful_payment(
        self,
        mock_callback,
    ):
        payment = self.make_payment()

        mock_callback.return_value = {
            "payment": payment,
            "result": "success",
            "message": "Payment successful.",
        }

        response = self.client.get(
            self.url,
            {
                "Authority": "A100000001",
                "Status": "OK",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["payment_id"], 42)
        self.assertEqual(response.data["order_id"], 125)
        self.assertEqual(
            response.data["payment_status"],
            "SUCCESS",
        )
        self.assertEqual(response.data["result"], "success")
        self.assertEqual(
            response.data["ref_id"],
            "987654321",
        )

        mock_callback.assert_called_once_with(
            authority="A100000001",
            gateway_status="OK",
        )

    @patch("payments.views.process_callback")
    def test_callback_returns_404_for_unknown_payment(
        self,
        mock_callback,
    ):
        mock_callback.side_effect = PaymentNotFoundError(
            "Payment not found."
        )

        response = self.client.get(
            self.url,
            {
                "Authority": "UNKNOWN",
                "Status": "OK",
            },
        )

        self.assertEqual(response.status_code, 404)

    @patch("payments.views.process_callback")
    def test_callback_returns_502_for_verification_error(
        self,
        mock_callback,
    ):
        mock_callback.side_effect = PaymentVerificationError(
            "Could not verify payment."
        )

        response = self.client.get(
            self.url,
            {
                "Authority": "A100000001",
                "Status": "OK",
            },
        )

        self.assertEqual(response.status_code, 502)

    @patch("payments.views.process_callback")
    def test_callback_returns_400_for_payment_error(
        self,
        mock_callback,
    ):
        mock_callback.side_effect = PaymentError(
            "Invalid payment."
        )

        response = self.client.get(
            self.url,
            {
                "Authority": "A100000001",
                "Status": "OK",
            },
        )

        self.assertEqual(response.status_code, 400)
