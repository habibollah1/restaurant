
import requests
from decimal import Decimal
from unittest.mock import Mock, patch
from django.test import SimpleTestCase, override_settings

from payments.gateways.zarinpal import (
    ZarinpalGateway,
    ZarinpalError,
    ZarinpalTimeoutError,
    ZarinpalConnectionError,
)


@override_settings(
    ZARINPAL_MERCHANT_ID="test-merchant-id",
    ZARINPAL_SANDBOX=False,
)
class ZarinpalProductionUrlTests(SimpleTestCase):

    def test_production_urls_match_current_gateway_docs(self):
        gateway = ZarinpalGateway()

        self.assertEqual(
            gateway.request_url,
            "https://payment.zarinpal.com/pg/v4/payment/request.json",
        )
        self.assertEqual(
            gateway.verify_url,
            "https://payment.zarinpal.com/pg/v4/payment/verify.json",
        )
        self.assertEqual(
            gateway.start_pay_url,
            "https://payment.zarinpal.com/pg/StartPay/",
        )


@override_settings(
    ZARINPAL_MERCHANT_ID="test-merchant-id",
    ZARINPAL_SANDBOX=True,
)
class ZarinpalGatewayTests(SimpleTestCase):

    def setUp(self):
        self.gateway = ZarinpalGateway()

    def test_toman_is_converted_to_rial(self):
        result = self.gateway._to_rial(Decimal("250000"))

        self.assertEqual(result, 2500000)

    def test_zero_amount_is_rejected(self):
        with self.assertRaises(ZarinpalError):
            self.gateway._to_rial(Decimal("0"))

    def test_negative_amount_is_rejected(self):
        with self.assertRaises(ZarinpalError):
            self.gateway._to_rial(Decimal("-1000"))

    def test_fractional_amount_is_rejected(self):
        with self.assertRaises(ZarinpalError):
            self.gateway._to_rial(Decimal("1000.55"))

    def test_normalize_code_accepts_negative_string_codes(self):
        self.assertEqual(
            self.gateway._normalize_code("-51"),
            -51,
        )

    def test_request_payment_returns_authority_and_payment_url(self):
        self.gateway._post = Mock(
            return_value={
                "data": {
                    "code": 100,
                    "authority": "A100000001",
                    "message": "Success",
                }
            }
        )

        result = self.gateway.request_payment(
            amount_toman=Decimal("250000"),
            callback_url="https://example.com/payments/callback/",
            description="Test payment",
        )

        expected_payload = {
            "merchant_id": "test-merchant-id",
            "amount": 2500000,
            "callback_url": "https://example.com/payments/callback/",
            "description": "Test payment",
        }

        self.gateway._post.assert_called_once_with(
            self.gateway.request_url,
            expected_payload,
        )

        self.assertEqual(result["authority"], "A100000001")
        self.assertEqual(
            result["payment_url"],
            self.gateway.start_pay_url + "A100000001",
        )

    def test_request_payment_rejects_unsuccessful_gateway_response(self):
        self.gateway._post = Mock(
            return_value={
                "data": {
                    "code": -9,
                    "message": "Request failed",
                }
            }
        )

        with self.assertRaises(ZarinpalError):
            self.gateway.request_payment(
                amount_toman=Decimal("250000"),
                callback_url="https://example.com/payments/callback/",
                description="Test payment",
            )

    def test_verify_payment_returns_successful_result(self):
        self.gateway._post = Mock(
            return_value={
                "data": {
                    "code": 100,
                    "ref_id": 987654321,
                    "message": "Payment verified",
                }
            }
        )

        result = self.gateway.verify_payment(
            amount_toman=Decimal("250000"),
            authority="A100000001",
        )

        expected_payload = {
            "merchant_id": "test-merchant-id",
            "amount": 2500000,
            "authority": "A100000001",
        }

        self.gateway._post.assert_called_once_with(
            self.gateway.verify_url,
            expected_payload,
        )

        self.assertEqual(result["code"], 100)
        self.assertEqual(result["ref_id"], 987654321)

    def test_verify_payment_accepts_already_verified_code_101(self):
        self.gateway._post = Mock(
            return_value={
                "data": {
                    "code": 101,
                    "ref_id": 987654321,
                    "message": "Already verified",
                }
            }
        )

        result = self.gateway.verify_payment(
            amount_toman=Decimal("250000"),
            authority="A100000001",
        )

        self.assertEqual(result["code"], 101)
        self.assertEqual(result["ref_id"], 987654321)

    def test_verify_payment_returns_definitive_failure_without_raising(self):
        self.gateway._post = Mock(
            return_value={
                "data": {
                    "code": -51,
                    "message": "Payment failed",
                }
            }
        )

        result = self.gateway.verify_payment(
            amount_toman=Decimal("250000"),
            authority="A100000001",
        )

        self.assertEqual(result["code"], -51)
        self.assertIsNone(result["ref_id"])
        self.assertEqual(result["message"], "Payment failed")

    def test_verify_payment_reads_failure_code_from_errors_object(self):
        self.gateway._post = Mock(
            return_value={
                "data": {},
                "errors": {
                    "code": "-54",
                    "message": "Invalid authority",
                },
            }
        )

        result = self.gateway.verify_payment(
            amount_toman=Decimal("250000"),
            authority="A100000001",
        )

        self.assertEqual(result["code"], -54)
        self.assertEqual(result["message"], "Invalid authority")


@override_settings(
    ZARINPAL_MERCHANT_ID="test-merchant-id",
    ZARINPAL_SANDBOX=True,
)
class ZarinpalGatewayErrorTests(SimpleTestCase):

    def setUp(self):
        self.gateway = ZarinpalGateway()

    @patch("payments.gateways.zarinpal.requests.post")
    def test_post_handles_connection_error(self, mock_post):
        mock_post.side_effect = requests.ConnectionError()

        with self.assertRaises(ZarinpalConnectionError):
            self.gateway._post(
                self.gateway.request_url,
                {},
            )

    @patch("payments.gateways.zarinpal.requests.post")
    def test_post_handles_timeout(self, mock_post):
        mock_post.side_effect = requests.Timeout()

        with self.assertRaises(ZarinpalTimeoutError):
            self.gateway._post(
                self.gateway.request_url,
                {},
            )

    @patch("payments.gateways.zarinpal.requests.post")
    def test_post_handles_http_error(self, mock_post):
        response = Mock()
        response.raise_for_status.side_effect = (
            requests.HTTPError("500 Server Error")
        )
        mock_post.return_value = response

        with self.assertRaises(ZarinpalError):
            self.gateway._post(
                self.gateway.request_url,
                {},
            )

    @patch("payments.gateways.zarinpal.requests.post")
    def test_post_handles_invalid_json(self, mock_post):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.side_effect = ValueError("Invalid JSON")
        mock_post.return_value = response

        with self.assertRaises(ZarinpalError):
            self.gateway._post(
                self.gateway.request_url,
                {},
            )

    @patch("payments.gateways.zarinpal.requests.post")
    def test_post_rejects_non_dictionary_response(self, mock_post):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = ["unexpected", "response"]
        mock_post.return_value = response

        with self.assertRaises(ZarinpalError):
            self.gateway._post(
                self.gateway.request_url,
                {},
            )

    def test_request_payment_rejects_missing_authority(self):
        self.gateway._post = Mock(
            return_value={
                "data": {
                    "code": 100,
                }
            }
        )

        with self.assertRaises(ZarinpalError):
            self.gateway.request_payment(
                amount_toman=Decimal("250000"),
                callback_url="https://example.com/callback/",
                description="Test payment",
            )

    def test_verify_payment_rejects_missing_data(self):
        self.gateway._post = Mock(
            return_value={}
        )

        with self.assertRaises(ZarinpalError):
            self.gateway.verify_payment(
                amount_toman=Decimal("250000"),
                authority="A100000001",
            )

    def test_request_payment_rejects_missing_data(self):
        self.gateway._post = Mock(
            return_value={}
        )

        with self.assertRaises(ZarinpalError):
            self.gateway.request_payment(
                amount_toman=Decimal("250000"),
                callback_url="https://example.com/callback/",
                description="Test payment",
            )

    def test_request_payment_rejects_non_dictionary_data(self):
        self.gateway._post = Mock(
            return_value={
                "data": ["unexpected"]
            }
        )

        with self.assertRaises(ZarinpalError):
            self.gateway.request_payment(
                amount_toman=Decimal("250000"),
                callback_url="https://example.com/callback/",
                description="Test payment",
            )

    def test_verify_payment_rejects_non_dictionary_data(self):
        self.gateway._post = Mock(
            return_value={"data": ["unexpected"]}
        )

        with self.assertRaises(ZarinpalError):
            self.gateway.verify_payment(
                amount_toman=Decimal("250000"),
                authority="A100000001",
            )
