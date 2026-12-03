
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings


class ZarinpalError(Exception):
    """Raised when communication with Zarinpal fails."""


class ZarinpalTimeoutError(ZarinpalError):
    """Raised when Zarinpal request times out."""


class ZarinpalConnectionError(ZarinpalError):
    """Raised when connection to Zarinpal is lost."""


class ZarinpalGateway:
    TIMEOUT = (5, 15)

    def __init__(self):
        self.merchant_id = settings.ZARINPAL_MERCHANT_ID
        self.sandbox = settings.ZARINPAL_SANDBOX

        if self.sandbox:
            base_url = "https://sandbox.zarinpal.com"
            self.start_pay_url = (
                "https://sandbox.zarinpal.com/pg/StartPay/"
            )
        else:
            # Request, verify, and StartPay hosts from the current Zarinpal
            # gateway docs: https://payment.zarinpal.com/pg/v4/payment/request.json
            # and https://payment.zarinpal.com/pg/StartPay/{authority}
            base_url = "https://payment.zarinpal.com"
            self.start_pay_url = (
                "https://payment.zarinpal.com/pg/StartPay/"
            )

        self.request_url = (
            f"{base_url}/pg/v4/payment/request.json"
        )
        self.verify_url = (
            f"{base_url}/pg/v4/payment/verify.json"
        )

    def _validate_configuration(self):
        if not self.merchant_id:
            raise ZarinpalError(
                "Zarinpal Merchant ID is not configured."
            )

    @staticmethod
    def _to_rial(amount_toman):
        try:
            amount = Decimal(str(amount_toman))
        except (InvalidOperation, TypeError, ValueError):
            raise ZarinpalError("Invalid payment amount.")

        if not amount.is_finite() or amount <= 0:
            raise ZarinpalError("Payment amount must be positive.")

        amount_rial = amount * 10

        if amount_rial != amount_rial.to_integral_value():
            raise ZarinpalError(
                "Payment amount cannot be converted to whole Rials."
            )

        return int(amount_rial)

    @staticmethod
    def _normalize_code(code):
        if isinstance(code, bool):
            return None

        if isinstance(code, int):
            return code

        if isinstance(code, str):
            try:
                return int(code)
            except ValueError:
                return None

        return None

    @classmethod
    def _extract_result_code(cls, result):
        """
        Parse Zarinpal v4 verify/request style payloads.

        Successful and definitive business results may appear in
        ``data`` or ``errors``. Transport/parse problems are not
        handled here.
        """
        if not isinstance(result, dict):
            return None, None, None

        code = None
        ref_id = None
        message = None

        data = result.get("data")
        if isinstance(data, dict):
            code = cls._normalize_code(data.get("code"))
            ref_id = data.get("ref_id")
            message = data.get("message")

        if code is None:
            errors = result.get("errors")
            if isinstance(errors, dict):
                code = cls._normalize_code(errors.get("code"))
                if message is None:
                    message = errors.get("message")
            elif isinstance(errors, list):
                for item in errors:
                    if not isinstance(item, dict):
                        continue
                    code = cls._normalize_code(item.get("code"))
                    if message is None:
                        message = item.get("message")
                    if code is not None:
                        break

        return code, ref_id, message

    @staticmethod
    def _post(url, payload):
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=ZarinpalGateway.TIMEOUT,
            )
            response.raise_for_status()
            result = response.json()

        except requests.Timeout as exc:
            raise ZarinpalTimeoutError(
                "Zarinpal request timed out. "
                "Payment outcome is unknown."
            ) from exc

        except requests.ConnectionError as exc:
            raise ZarinpalConnectionError(
                "Connection to Zarinpal was lost. "
                "Payment outcome is unknown."
            ) from exc

        except requests.RequestException as exc:
            raise ZarinpalError(
                "Could not communicate with Zarinpal."
            ) from exc

        except ValueError as exc:
            raise ZarinpalError(
                "Zarinpal returned an invalid response."
            ) from exc

        if not isinstance(result, dict):
            raise ZarinpalError(
                "Unexpected response from Zarinpal."
            )

        return result

    def request_payment(
        self,
        amount_toman,
        callback_url,
        description,
        metadata=None,
    ):
        self._validate_configuration()

        if not callback_url:
            raise ZarinpalError("Callback URL is required.")

        if not description:
            raise ZarinpalError("Payment description is required.")

        payload = {
            "merchant_id": self.merchant_id,
            "amount": self._to_rial(amount_toman),
            "callback_url": callback_url,
            "description": description,
        }

        if metadata:
            payload["metadata"] = metadata

        result = self._post(self.request_url, payload)

        data = result.get("data")

        if not isinstance(data, dict):
            raise ZarinpalError(
                "Unexpected payment request response from Zarinpal."
            )

        code = self._normalize_code(data.get("code"))

        if code != 100:
            errors = result.get("errors") or {}
            raise ZarinpalError(
                f"Payment request failed: {errors or data}"
            )

        authority = data.get("authority")

        if not authority:
            raise ZarinpalError(
                "Zarinpal did not return an authority."
            )

        return {
            "authority": authority,
            "payment_url": self.start_pay_url + authority,
        }

    def verify_payment(self, amount_toman, authority):
        """
        Verify a payment with Zarinpal.

        Returns a structured result for any definitive gateway code,
        including unsuccessful codes. Raises only for configuration,
        transport, timeout, connection, or unparsable responses where
        the payment outcome remains unknown.
        """
        self._validate_configuration()

        if not authority:
            raise ZarinpalError("Authority is required.")

        payload = {
            "merchant_id": self.merchant_id,
            "amount": self._to_rial(amount_toman),
            "authority": authority,
        }

        result = self._post(self.verify_url, payload)

        code, ref_id, message = self._extract_result_code(result)

        if code is None:
            raise ZarinpalError(
                "Unexpected payment verification response from Zarinpal."
            )

        return {
            "code": code,
            "ref_id": ref_id,
            "message": message or f"Gateway verification code: {code}",
        }
