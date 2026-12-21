
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from menu.models import Customer, Order
from payments.gateways.zarinpal import (
    ZarinpalConnectionError,
    ZarinpalTimeoutError,
)
from payments.models import Payment


User = get_user_model()

FRONTEND = "http://localhost:5173"
BACKEND = "http://localhost:8000"


@override_settings(
    FRONTEND_BASE_URL=FRONTEND,
    PUBLIC_BACKEND_URL=BACKEND,
)
class PaymentCallbackRedirectIntegrationTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="callback_redirect_user",
            email="callback_redirect@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Callback address",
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
            authority="A-REDIRECT-001",
            status=Payment.Status.PENDING,
        )
        self.url = "/payments/callback/"

    def _assert_redirect(self, response, *, path, order_id=None):
        self.assertEqual(response.status_code, 302)
        parsed = urlparse(response["Location"])
        self.assertEqual(f"{parsed.scheme}://{parsed.netloc}", FRONTEND)
        self.assertEqual(parsed.path, path)
        query = parse_qs(parsed.query)
        self.assertEqual(query["result"], [path.rsplit("/", 1)[-1]])
        if order_id is None:
            self.assertNotIn("order_id", query)
        else:
            self.assertEqual(query["order_id"], [str(order_id)])
        body = response.content.decode("utf-8", errors="ignore")
        self.assertNotIn(self.payment.authority, body)
        self.assertNotIn("Authority", query)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_successful_verify_redirects_to_success(self, mock_verify):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "987654321",
            "message": "Payment successful",
        }

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self._assert_redirect(
            response,
            path="/payment/success",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        mock_verify.assert_called_once()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_failed_verify_redirects_to_failed(self, mock_verify):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "Payment verification failed",
        }

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self._assert_redirect(
            response,
            path="/payment/failed",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.FAILED)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_canceled_gateway_status_redirects_to_failed(self, mock_verify):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "canceled",
        }

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "NOK"},
        )

        self.payment.refresh_from_db()
        self._assert_redirect(
            response,
            path="/payment/failed",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.CANCELED)
        mock_verify.assert_called_once_with(
            amount_toman=self.payment.amount,
            authority=self.payment.authority,
        )

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_verify_timeout_redirects_to_pending_without_mutation(
        self,
        mock_verify,
    ):
        mock_verify.side_effect = ZarinpalTimeoutError("timeout")

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self._assert_redirect(
            response,
            path="/payment/pending",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_verify_connection_error_redirects_to_pending_without_mutation(
        self,
        mock_verify,
    ):
        mock_verify.side_effect = ZarinpalConnectionError("connection lost")

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self._assert_redirect(
            response,
            path="/payment/pending",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    def test_unknown_authority_redirects_to_failed_without_leak(self):
        response = self.client.get(
            self.url,
            {"Authority": "DOES-NOT-EXIST", "Status": "OK"},
        )

        self._assert_redirect(response, path="/payment/failed")
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_ok_status_without_successful_verify_is_not_success(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "not paid",
        }

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self._assert_redirect(
            response,
            path="/payment/failed",
            order_id=self.order.id,
        )
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_repeated_success_callback_stays_on_success(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "111",
            "message": "ok",
        }

        first = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )
        second = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self._assert_redirect(
            first,
            path="/payment/success",
            order_id=self.order.id,
        )
        self._assert_redirect(
            second,
            path="/payment/success",
            order_id=self.order.id,
        )
        mock_verify.assert_called_once()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_duplicate_second_success_redirects_to_failed(
        self,
        mock_verify,
    ):
        mock_verify.side_effect = [
            {
                "code": 100,
                "ref_id": "111",
                "message": "ok",
            },
            {
                "code": 100,
                "ref_id": "222",
                "message": "ok again",
            },
        ]
        second_payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A-REDIRECT-002",
            status=Payment.Status.PENDING,
        )

        first = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )
        second = self.client.get(
            self.url,
            {"Authority": second_payment.authority, "Status": "OK"},
        )

        self.payment.refresh_from_db()
        second_payment.refresh_from_db()
        self.order.refresh_from_db()

        self._assert_redirect(
            first,
            path="/payment/success",
            order_id=self.order.id,
        )
        self._assert_redirect(
            second,
            path="/payment/failed",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(second_payment.status, Payment.Status.DUPLICATE)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_callback_does_not_pay_already_canceled_order(
        self,
        mock_verify,
    ):
        self.order.status = Order.STATUS_ORDER_CANCELED
        self.order.save(update_fields=["status"])
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "333",
            "message": "ok",
        }

        response = self.client.get(
            self.url,
            {"Authority": self.payment.authority, "Status": "OK"},
        )

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self._assert_redirect(
            response,
            path="/payment/failed",
            order_id=self.order.id,
        )
        self.assertEqual(self.payment.status, Payment.Status.DUPLICATE)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_CANCELED)

    def test_redirect_ignores_attacker_controlled_next_query(self):
        response = self.client.get(
            self.url,
            {
                "Authority": "DOES-NOT-EXIST",
                "Status": "OK",
                "next": "https://evil.example/phish",
                "return_url": "https://evil.example/phish",
            },
        )

        self._assert_redirect(response, path="/payment/failed")
        self.assertNotIn("evil.example", response["Location"])
