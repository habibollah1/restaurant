
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from menu.models import Cart, CartItem, Category, Coupon, Customer, Food, Order
from menu.serializers import OrderCreateSerializer
from payments.models import Payment
from payments.services import (
    initiate_payment,
    PaymentError,
    PaymentAlreadyCompletedError,
    PaymentInitializationInProgressError,
)
from payments.gateways.zarinpal import (
    ZarinpalError,
    ZarinpalTimeoutError,
    ZarinpalConnectionError,
)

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
        self.assertEqual(payment.amount, self.order.total_price)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(result["payment"].id, payment.id)
        self.assertEqual(
            result["payment_url"],
            "https://sandbox.zarinpal.com/pg/StartPay/A100000001",
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_gateway_error_marks_payment_as_failed(self, mock_request):
        mock_request.side_effect = ZarinpalError(
            "Payment request failed."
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
        self.assertIn("Payment request failed", payment.failure_message)

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_connection_error_keeps_pending_without_new_authority(
        self, mock_request
    ):
        mock_request.side_effect = ZarinpalConnectionError(
            "Connection to Zarinpal was lost."
        )

        with self.assertRaises(PaymentInitializationInProgressError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        payment = Payment.objects.get(order=self.order)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertIsNone(payment.authority)
        self.assertTrue(payment.failure_message)

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_timeout_keeps_pending_without_new_authority(
        self, mock_request
    ):
        mock_request.side_effect = ZarinpalTimeoutError(
            "Zarinpal request timed out."
        )

        with self.assertRaises(PaymentInitializationInProgressError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        payment = Payment.objects.get(order=self.order)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertIsNone(payment.authority)

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_fresh_pending_payment_without_authority_blocks_retry(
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

    @override_settings(PAYMENT_INIT_STALE_SECONDS=60)
    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_stale_pending_payment_without_authority_can_retry(
        self, mock_request
    ):
        payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority=None,
            status=Payment.Status.PENDING,
        )
        Payment.objects.filter(pk=payment.pk).update(
            created_at=timezone.now() - timedelta(seconds=120),
        )
        mock_request.return_value = {
            "authority": "A100000030",
            "payment_url": (
                "https://sandbox.zarinpal.com/pg/StartPay/A100000030"
            ),
        }

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=self.callback_url,
        )

        payment.refresh_from_db()
        self.assertEqual(result["payment"].id, payment.id)
        self.assertEqual(payment.authority, "A100000030")
        mock_request.assert_called_once()

    @patch("payments.services.ZarinpalGateway.request_payment")
    def test_retry_after_request_timeout_reuses_pending_payment(
        self, mock_request
    ):
        mock_request.side_effect = [
            ZarinpalTimeoutError("Zarinpal request timed out."),
            {
                "authority": "A100000020",
                "payment_url": (
                    "https://sandbox.zarinpal.com/pg/StartPay/A100000020"
                ),
            },
        ]

        with self.assertRaises(PaymentInitializationInProgressError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=self.callback_url,
        )

        payment = Payment.objects.get(order=self.order)
        self.assertEqual(result["payment"].id, payment.id)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.authority, "A100000020")
        self.assertEqual(payment.failure_message, "")
        self.assertEqual(mock_request.call_count, 2)
        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            1,
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_pending_with_authority_unknown_outcome_blocks_new_authority(
        self,
        mock_verify,
        mock_request,
    ):
        Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000002",
            status=Payment.Status.PENDING,
        )

        mock_verify.side_effect = ZarinpalTimeoutError(
            "Zarinpal request timed out."
        )

        with self.assertRaises(PaymentInitializationInProgressError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        mock_request.assert_not_called()
        self.assertEqual(
            Payment.objects.filter(
                order=self.order,
                status=Payment.Status.PENDING,
            ).count(),
            1,
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_retry_after_definitive_failure_creates_new_authority(
        self,
        mock_verify,
        mock_request,
    ):
        old_payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000003",
            status=Payment.Status.PENDING,
        )

        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "Payment failed",
        }
        mock_request.return_value = {
            "authority": "A100000004",
            "payment_url": (
                "https://sandbox.zarinpal.com/pg/StartPay/A100000004"
            ),
        }

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=self.callback_url,
        )

        old_payment.refresh_from_db()
        new_payment = result["payment"]

        mock_verify.assert_called_once_with(
            amount_toman=Decimal("500000.00"),
            authority="A100000003",
        )
        mock_request.assert_called_once()

        self.assertEqual(old_payment.status, Payment.Status.FAILED)
        self.assertNotEqual(new_payment.id, old_payment.id)
        self.assertEqual(new_payment.authority, "A100000004")
        self.assertEqual(new_payment.status, Payment.Status.PENDING)
        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            2,
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_retry_after_canceled_payment_creates_new_authority(
        self,
        mock_verify,
        mock_request,
    ):
        Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000010",
            status=Payment.Status.CANCELED,
            failure_message="Canceled by user",
        )

        mock_request.return_value = {
            "authority": "A100000011",
            "payment_url": (
                "https://sandbox.zarinpal.com/pg/StartPay/A100000011"
            ),
        }

        result = initiate_payment(
            order_id=self.order.id,
            user=self.user,
            callback_url=self.callback_url,
        )

        mock_verify.assert_not_called()
        mock_request.assert_called_once()
        self.assertEqual(result["payment"].authority, "A100000011")
        self.assertEqual(
            Payment.objects.filter(order=self.order).count(),
            2,
        )

    @patch("payments.services.ZarinpalGateway.request_payment")
    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_retry_when_previous_authority_already_paid(
        self,
        mock_verify,
        mock_request,
    ):
        Payment.objects.create(
            order=self.order,
            amount=Decimal("500000.00"),
            authority="A100000005",
            status=Payment.Status.PENDING,
        )

        mock_verify.return_value = {
            "code": 100,
            "ref_id": "999888777",
            "message": "Payment successful",
        }

        with self.assertRaises(PaymentAlreadyCompletedError):
            initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        mock_request.assert_not_called()
        self.order.refresh_from_db()
        payment = Payment.objects.get(authority="A100000005")
        self.assertEqual(payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)

    @patch("payments.gateways.zarinpal.requests.post")
    def test_amount_sent_to_gateway_is_rial_matching_order_toman(
        self,
        mock_post,
    ):
        response = mock_post.return_value
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "data": {
                "code": 100,
                "authority": "A100000020",
                "message": "Success",
            }
        }

        with self.settings(
            ZARINPAL_MERCHANT_ID="test-merchant-id",
            ZARINPAL_SANDBOX=True,
        ):
            result = initiate_payment(
                order_id=self.order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        sent_payload = mock_post.call_args.kwargs["json"]

        self.assertEqual(sent_payload["amount"], 5000000)
        self.assertEqual(result["payment"].amount, Decimal("500000.00"))
        self.assertEqual(result["payment"].amount, self.order.total_price)


class OrderPaymentAmountCompatibilityTests(TestCase):
    """Order checkout rounding must stay aligned with Payment and Zarinpal."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="amount_compat_user",
            email="amount_compat@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Amount Compat Address",
        )
        self.category = Category.objects.create(name="Amount Compat Category")
        self.factory = APIRequestFactory()
        self.callback_url = "https://example.com/payments/callback/"

    def _create_rounded_order(self):
        food = Food.objects.create(
            category=self.category,
            name="Amount Compat Food",
            price=Decimal("101.00"),
            discount_percent=0,
        )
        cart = Cart.objects.create(customer=self.customer)
        CartItem.objects.create(cart=cart, food=food, quantity=1)

        now = timezone.now()
        coupon = Coupon.objects.create(
            code="COMPAT15PCT",
            discount=Decimal("15.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            active=True,
            start_date=now - timezone.timedelta(days=1),
            expiration_date=now + timezone.timedelta(days=10),
            minimum_purchase=Decimal("0.00"),
            max_usage=0,
        )
        cart.coupon = coupon
        cart.save(update_fields=["coupon"])

        request = self.factory.post("/")
        request.user = self.user
        serializer = OrderCreateSerializer(
            data={"cart_id": cart.id},
            context={"request": request},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        return serializer.save()

    @patch("payments.gateways.zarinpal.requests.post")
    def test_payment_amount_matches_rounded_order_and_rial_payload(
        self,
        mock_post,
    ):
        order = self._create_rounded_order()

        # Raw total would be 85.85; stored payable total must be 86 toman.
        self.assertEqual(order.total_price, Decimal("86"))
        self.assertEqual(
            order.total_price,
            order.total_price.to_integral_value(),
        )

        response = mock_post.return_value
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "data": {
                "code": 100,
                "authority": "A300000001",
                "message": "Success",
            }
        }

        with self.settings(
            ZARINPAL_MERCHANT_ID="test-merchant-id",
            ZARINPAL_SANDBOX=True,
        ):
            result = initiate_payment(
                order_id=order.id,
                user=self.user,
                callback_url=self.callback_url,
            )

        payment = result["payment"]
        sent_payload = mock_post.call_args.kwargs["json"]

        self.assertEqual(payment.amount, order.total_price)
        self.assertEqual(payment.amount, Decimal("86"))
        self.assertEqual(sent_payload["amount"], 860)
        self.assertEqual(
            sent_payload["amount"],
            int(order.total_price * 10),
        )
