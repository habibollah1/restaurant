from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from menu.models import Customer, Order
from payments.models import Payment
from payments.services import (
    OnlinePaymentDisabledError,
    initiate_payment,
    process_callback,
)

User = get_user_model()

FRONTEND = "http://localhost:5173"
BACKEND = "http://localhost:8000"


@override_settings(
    ONLINE_PAYMENT_ENABLED=False,
    FRONTEND_BASE_URL=FRONTEND,
    PUBLIC_BACKEND_URL=BACKEND,
)
class DisabledOnlinePaymentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="disabled_pay_user",
            email="disabled_pay_user@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Disabled payment address",
        )
        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("500000.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("500000.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        self.client.force_authenticate(user=self.user)

    @patch("payments.views.initiate_payment")
    @patch("payments.gateways.zarinpal.ZarinpalGateway.request_payment")
    def test_start_payment_returns_503_without_creating_payment_or_calling_gateway(
        self,
        mock_request,
        mock_initiate,
    ):
        response = self.client.post(
            "/payments/start/",
            {"order_id": self.order.id},
            format="json",
        )

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data["detail"],
            "Online payment is temporarily unavailable.",
        )
        self.assertEqual(Payment.objects.filter(order=self.order).count(), 0)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        mock_initiate.assert_not_called()
        mock_request.assert_not_called()
        self.assertNotIn("authority", response.data)
        self.assertNotIn("payment_url", response.data)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_initiate_payment_service_does_not_create_payment_or_call_gateway(
        self,
        mock_request,
        mock_verify,
    ):
        with self.assertRaises(OnlinePaymentDisabledError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=f"{BACKEND}/payments/callback/",
            )

        self.order.refresh_from_db()
        self.assertEqual(Payment.objects.filter(order=self.order).count(), 0)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        mock_request.assert_not_called()
        mock_verify.assert_not_called()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_process_callback_service_does_not_verify_or_mark_order_paid(
        self,
        mock_verify,
    ):
        payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A-SERVICE-DISABLED",
            status=Payment.Status.PENDING,
        )

        with self.assertRaises(OnlinePaymentDisabledError):
            process_callback(payment.authority, "OK")

        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        mock_verify.assert_not_called()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_invalid_callback_cannot_confirm_payment(self, mock_verify):
        response = self.client.get(
            "/payments/callback/",
            {"Authority": "A-FAKE-DISABLED", "Status": "OK"},
        )

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        parsed = urlparse(response["Location"])
        self.assertEqual(parsed.path, "/payment/failed")
        query = parse_qs(parsed.query)
        self.assertEqual(query["result"], ["failed"])
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        mock_verify.assert_not_called()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_callback_does_not_settle_existing_pending_payment(self, mock_verify):
        payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A-PENDING-DISABLED",
            status=Payment.Status.PENDING,
        )

        response = self.client.get(
            "/payments/callback/",
            {"Authority": payment.authority, "Status": "OK"},
        )

        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(urlparse(response["Location"]).path, "/payment/failed")
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        mock_verify.assert_not_called()

    def test_payment_status_reports_existing_state_without_changing_it(self):
        response = self.client.get(
            "/payments/status/",
            {"order_id": self.order.id},
        )

        self.order.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order_status"], Order.STATUS_ORDER_UNPAID)
        self.assertEqual(response.data["payment_status"], "none")
        self.assertIsNone(response.data["payment_id"])
        self.assertEqual(Payment.objects.filter(order=self.order).count(), 0)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)


@override_settings(
    ONLINE_PAYMENT_ENABLED=False,
    COUPON_RESERVATION_TTL_MINUTES=30,
)
class DisabledOnlinePaymentExpiryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="disabled_expire_user",
            email="disabled_expire_user@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Disabled expiry address",
        )
        self.frozen_now = timezone.now()

    def _order(self):
        return Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("500000.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("500000.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

    def _age(self, order):
        Order.objects.filter(pk=order.pk).update(
            datetime_created=self.frozen_now - timedelta(minutes=40)
        )
        order.refresh_from_db()

    def _run(self):
        stdout = StringIO()
        stderr = StringIO()
        with patch(
            "menu.management.commands.expire_unpaid_orders.timezone.now",
            return_value=self.frozen_now,
        ):
            call_command("expire_unpaid_orders", stdout=stdout, stderr=stderr)
        return stdout.getvalue(), stderr.getvalue()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_expiry_cancels_unpaid_order_without_payment(self, mock_verify):
        order = self._order()
        self._age(order)

        stdout, stderr = self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(Payment.objects.filter(order=order).count(), 0)
        self.assertIn(f"canceled order {order.pk}", stdout)
        self.assertEqual(stderr, "")
        mock_verify.assert_not_called()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_expiry_does_not_verify_or_change_pending_authority(
        self,
        mock_verify,
    ):
        order = self._order()
        self._age(order)
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-DISABLED",
            status=Payment.Status.PENDING,
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.authority, "A-EXPIRE-DISABLED")
        self.assertIn(
            f"skipped order {order.pk}: pending payment outcome unknown",
            stdout,
        )
        self.assertEqual(stderr, "")
        mock_verify.assert_not_called()


@override_settings(ONLINE_PAYMENT_ENABLED=True)
class EnabledOnlinePaymentServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="enabled_pay_user",
            email="enabled_pay_user@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Enabled payment address",
        )
        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("500000.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("500000.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_enabled_initiate_payment_still_calls_gateway(self, mock_request):
        mock_request.return_value = {
            "authority": "A-ENABLED-1",
            "payment_url": "https://payment.zarinpal.com/pg/StartPay/A-ENABLED-1",
        }

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=f"{BACKEND}/payments/callback/",
        )

        payment = Payment.objects.get(order=self.order)
        mock_request.assert_called_once()
        self.assertEqual(payment.authority, "A-ENABLED-1")
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(
            result["payment_url"],
            "https://payment.zarinpal.com/pg/StartPay/A-ENABLED-1",
        )

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_enabled_callback_still_verifies_and_marks_order_paid(
        self,
        mock_verify,
    ):
        payment = Payment.objects.create(
            order=self.order,
            amount=self.order.total_price,
            authority="A-ENABLED-CALLBACK",
            status=Payment.Status.PENDING,
        )
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "REF-ENABLED-1",
            "message": "ok",
        }

        result = process_callback(payment.authority, "OK")

        payment.refresh_from_db()
        self.order.refresh_from_db()
        mock_verify.assert_called_once()
        self.assertEqual(result["result"], "success")
        self.assertEqual(payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
