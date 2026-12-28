
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from payments.services import (
    PaymentError,
    OrderNotFoundError,
    OrderAccessDeniedError,
    PaymentNotFoundError,
    PaymentFinalizationError,
    PaymentVerificationError,
)


FRONTEND = "http://localhost:5173"
BACKEND = "http://localhost:8000"


@override_settings(
    FRONTEND_BASE_URL=FRONTEND,
    PUBLIC_BACKEND_URL=BACKEND,
)
class StartPaymentAPITests(SimpleTestCase):
    databases = {"default"}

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
            f"{BACKEND}/payments/callback/",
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


@override_settings(
    FRONTEND_BASE_URL=FRONTEND,
    PUBLIC_BACKEND_URL=BACKEND,
)
class PaymentCallbackAPITests(SimpleTestCase):
    databases = {"default"}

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

    def _assert_frontend_redirect(
        self,
        response,
        *,
        path,
        order_id=None,
        notice=None,
    ):
        self.assertEqual(response.status_code, 302)
        parsed = urlparse(response["Location"])
        self.assertEqual(parsed.scheme, "http")
        self.assertEqual(parsed.netloc, "localhost:5173")
        self.assertEqual(parsed.path, path)
        query = parse_qs(parsed.query)
        self.assertEqual(query.get("result"), [path.rsplit("/", 1)[-1]])
        if order_id is None:
            self.assertNotIn("order_id", query)
        else:
            self.assertEqual(query.get("order_id"), [str(order_id)])
        self.assertNotIn("Authority", query)
        self.assertNotIn("ref_id", query)
        if notice is None:
            self.assertNotIn("notice", query)
        else:
            self.assertEqual(query.get("notice"), [notice])

    @patch("payments.views.process_callback")
    def test_callback_missing_params_redirects_to_failed(
        self,
        mock_callback,
    ):
        response = self.client.get(self.url)

        self._assert_frontend_redirect(
            response,
            path="/payment/failed",
        )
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

        self._assert_frontend_redirect(
            response,
            path="/payment/success",
            order_id=125,
        )
        mock_callback.assert_called_once_with(
            authority="A100000001",
            gateway_status="OK",
        )

    @patch("payments.views.process_callback")
    def test_callback_redirects_failed_result(
        self,
        mock_callback,
    ):
        mock_callback.return_value = {
            "payment": SimpleNamespace(id=1, order_id=10),
            "result": "failed",
            "message": "failed",
        }

        response = self.client.get(
            self.url,
            {"Authority": "A1", "Status": "OK"},
        )

        self._assert_frontend_redirect(
            response,
            path="/payment/failed",
            order_id=10,
        )

    @patch("payments.views.process_callback")
    def test_callback_redirects_canceled_result_to_failed(
        self,
        mock_callback,
    ):
        mock_callback.return_value = {
            "payment": SimpleNamespace(id=1, order_id=11),
            "result": "canceled",
            "message": "canceled",
        }

        response = self.client.get(
            self.url,
            {"Authority": "A1", "Status": "NOK"},
        )

        self._assert_frontend_redirect(
            response,
            path="/payment/failed",
            order_id=11,
        )

    @patch("payments.views.process_callback")
    def test_callback_unknown_payment_redirects_to_failed(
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

        self._assert_frontend_redirect(
            response,
            path="/payment/failed",
        )

    @patch("payments.views.process_callback")
    def test_callback_verification_error_redirects_to_pending(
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

        self._assert_frontend_redirect(
            response,
            path="/payment/pending",
        )
        # No order_id when process_callback raises before a payment is known.

    @patch("payments.views.process_callback")
    def test_finalization_error_redirects_to_pending_with_notice(
        self,
        mock_callback,
    ):
        mock_callback.side_effect = PaymentFinalizationError(
            "Saving the payment result hit a database deadlock.",
            payment=self.make_payment(),
        )

        response = self.client.get(
            self.url,
            {
                "Authority": "A100000001",
                "Status": "OK",
            },
        )

        self._assert_frontend_redirect(
            response,
            path="/payment/pending",
            order_id=125,
            notice="finalization_pending",
        )

    @patch("payments.views.process_callback")
    def test_callback_payment_error_redirects_to_failed(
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

        self._assert_frontend_redirect(
            response,
            path="/payment/failed",
        )
