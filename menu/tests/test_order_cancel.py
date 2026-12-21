"""Cancel-order API, status transitions, and payment/coupon interactions."""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from menu.admin import OrderAdmin
from menu.coupons import reserve_coupon_for_order
from menu.models import (
    Category,
    Coupon,
    CouponUsage,
    Customer,
    Food,
    Order,
)
from menu.order_status import (
    OrderNotCancelableError,
    OrderStatusTransitionError,
    cancel_order,
    mark_order_paid,
)
from payments.gateways.zarinpal import ZarinpalTimeoutError
from payments.models import Payment
from payments.services import PaymentVerificationError, process_callback


User = get_user_model()


class OrderCancelAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="cancel-owner",
            email="cancel-owner@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Cancel Address",
        )
        self.other_user = User.objects.create_user(
            username="cancel-other",
            email="cancel-other@example.com",
            password="TestPass123!",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )
        self.admin = User.objects.create_superuser(
            username="cancel-admin",
            email="cancel-admin@example.com",
            password="AdminPass123!",
        )
        self.category = Category.objects.create(
            name="Cancel Cat",
            description="Cancel category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Cancel Food",
            description="Cancel food",
            price=Decimal("50.00"),
        )

    def _unpaid_order(self, *, customer=None, coupon=None):
        return Order.objects.create(
            customer=customer or self.customer,
            coupon=coupon,
            subtotal=Decimal("50.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("50.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

    def test_owner_can_cancel_unpaid_order(self):
        order = self._unpaid_order()
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], Order.STATUS_ORDER_CANCELED)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)

    def test_owner_cannot_cancel_paid_order_returns_409(self):
        order = self._unpaid_order()
        order.status = Order.STATUS_ORDER_PAID
        order.save(update_fields=["status"])
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)

    def test_owner_cannot_cancel_another_users_order_returns_404(self):
        order = self._unpaid_order(customer=self.other_customer)
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)

    def test_unauthenticated_cancel_is_rejected(self):
        order = self._unpaid_order()

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)

    def test_repeat_cancel_is_idempotent(self):
        order = self._unpaid_order()
        self.client.force_authenticate(user=self.user)

        first = self.client.post(f"/orders/{order.id}/cancel/")
        second = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(second.data["status"], Order.STATUS_ORDER_CANCELED)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)

    def test_cancel_releases_coupon_reservation(self):
        coupon = Coupon.objects.create(
            code="CANCELREL10",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal("0.00"),
            max_usage=0,
            active=True,
        )
        order = self._unpaid_order(coupon=coupon)
        reserve_coupon_for_order(coupon, self.customer, order)
        self.assertTrue(
            CouponUsage.objects.filter(
                order=order,
                status=CouponUsage.Status.RESERVED,
            ).exists()
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(CouponUsage.objects.filter(order=order).exists())

    def test_cancel_does_not_release_consumed_coupon_on_paid_order(self):
        coupon = Coupon.objects.create(
            code="CANCELKEEP10",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal("0.00"),
            max_usage=0,
            active=True,
        )
        order = self._unpaid_order(coupon=coupon)
        reserve_coupon_for_order(coupon, self.customer, order)
        order.status = Order.STATUS_ORDER_PAID
        order.save(update_fields=["status"])
        usage = CouponUsage.objects.get(order=order)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        usage.refresh_from_db()
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.assertEqual(usage.order_id, order.pk)

    def test_cancel_rejected_while_payment_is_pending(self):
        order = self._unpaid_order()
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            gateway=Payment.Gateway.ZARINPAL,
            authority="A-CANCEL-PENDING",
            status=Payment.Status.PENDING,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.authority, "A-CANCEL-PENDING")

    def test_cancel_allowed_after_failed_payment(self):
        order = self._unpaid_order()
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            gateway=Payment.Gateway.ZARINPAL,
            authority="A-CANCEL-FAILED",
            status=Payment.Status.FAILED,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(payment.status, Payment.Status.FAILED)

    def test_admin_cannot_patch_order_status_directly(self):
        order = self._unpaid_order()
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"/orders/{order.id}/",
            {"status": Order.STATUS_ORDER_CANCELED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)

    def test_admin_cannot_patch_paid_or_revive_canceled(self):
        unpaid = self._unpaid_order()
        paid = self._unpaid_order()
        paid.status = Order.STATUS_ORDER_PAID
        paid.save(update_fields=["status"])
        canceled = self._unpaid_order()
        canceled.status = Order.STATUS_ORDER_CANCELED
        canceled.save(update_fields=["status"])
        self.client.force_authenticate(user=self.admin)

        for order, target in (
            (paid, Order.STATUS_ORDER_CANCELED),
            (canceled, Order.STATUS_ORDER_PAID),
            (canceled, Order.STATUS_ORDER_UNPAID),
            (unpaid, Order.STATUS_ORDER_PAID),
        ):
            with self.subTest(order_id=order.id, target=target):
                response = self.client.patch(
                    f"/orders/{order.id}/",
                    {"status": target},
                    format="json",
                )
                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_admin_can_cancel_unpaid_via_cancel_endpoint(self):
        order = self._unpaid_order(customer=self.other_customer)
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(f"/orders/{order.id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)

    def test_order_with_payment_cannot_be_deleted(self):
        order = self._unpaid_order()
        Payment.objects.create(
            order=order,
            amount=order.total_price,
            gateway=Payment.Gateway.ZARINPAL,
            authority="A-CANCEL-DELETE",
            status=Payment.Status.PENDING,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(f"/orders/{order.id}/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Order.objects.filter(pk=order.pk).exists())

    def test_order_without_payment_can_still_be_deleted_by_admin(self):
        order = self._unpaid_order()
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(f"/orders/{order.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Order.objects.filter(pk=order.pk).exists())


class OrderCancelPaymentCallbackTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="cancel-pay",
            email="cancel-pay@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Pay Address",
        )
        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("100.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        self.payment = Payment.objects.create(
            order=self.order,
            amount=self.order.total_price,
            gateway=Payment.Gateway.ZARINPAL,
            authority="A-CANCEL-CB-001",
            status=Payment.Status.PENDING,
        )

    def test_cancel_is_rejected_while_pending_payment_exists(self):
        with self.assertRaises(OrderNotCancelableError):
            cancel_order(self.order.pk)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(self.payment.status, Payment.Status.PENDING)

    def test_cancel_succeeds_when_pending_payment_has_no_authority(self):
        self.payment.authority = None
        self.payment.save(update_fields=["authority"])

        canceled = cancel_order(self.order.pk)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(canceled.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(self.payment.status, Payment.Status.FAILED)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_successful_callback_after_rejected_cancel_marks_order_paid(
        self,
        mock_verify,
    ):
        with self.assertRaises(OrderNotCancelableError):
            cancel_order(self.order.pk)

        mock_verify.return_value = {
            "code": 100,
            "ref_id": "REF-AFTER-CANCEL",
            "card_pan": "",
            "fee": 0,
        }

        result = process_callback(self.payment.authority, "OK")

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(result["result"], "success")
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        mock_verify.assert_called_once()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_repeated_successful_callback_after_rejected_cancel_is_idempotent(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "REF-REPEAT-CANCEL",
            "message": "ok",
        }

        with self.assertRaises(OrderNotCancelableError):
            cancel_order(self.order.pk)

        first = process_callback(self.payment.authority, "OK")
        second = process_callback(self.payment.authority, "OK")

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(first["result"], "success")
        self.assertEqual(second["result"], "success")
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        mock_verify.assert_called_once()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_timeout_keeps_payment_pending_and_blocks_cancel(
        self,
        mock_verify,
    ):
        mock_verify.side_effect = ZarinpalTimeoutError("timeout")

        with self.assertRaises(PaymentVerificationError):
            process_callback(self.payment.authority, "OK")

        with self.assertRaises(OrderNotCancelableError):
            cancel_order(self.order.pk)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.PENDING)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)
        mock_verify.assert_called_once()

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_failed_callback_then_cancel_keeps_states_consistent(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "Failed",
        }

        result = process_callback(self.payment.authority, "OK")
        cancel_order(self.order.pk)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(result["result"], "failed")
        self.assertEqual(self.payment.status, Payment.Status.FAILED)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_CANCELED)
        mock_verify.assert_called_once()


class OrderStatusServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="status-svc",
            email="status-svc@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Status Address",
        )
        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("20.00"),
            total_price=Decimal("20.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )

    def test_mark_order_paid_then_cancel_raises(self):
        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=self.order.pk)
            mark_order_paid(locked)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        with self.assertRaises(OrderNotCancelableError):
            cancel_order(self.order.pk)

    def test_cancel_then_mark_paid_raises_transition_error(self):
        cancel_order(self.order.pk)
        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=self.order.pk)
            with self.assertRaises(OrderStatusTransitionError):
                mark_order_paid(locked)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_ORDER_CANCELED)

    def test_mark_paid_is_idempotent_when_already_paid(self):
        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=self.order.pk)
            mark_order_paid(locked)
            again = mark_order_paid(locked)
        self.assertEqual(again.status, Order.STATUS_ORDER_PAID)


class CancelVersusPayOrderingTest(TransactionTestCase):
    """
    Sequential lock-ordering checks for cancel vs pay.

    True parallel threads are not reliable across this project's MySQL
    test setup; these cases assert the transactional outcomes that the
    row-lock design guarantees when one path commits before the other.
    """

    def setUp(self):
        self.user = User.objects.create_user(
            username="race-user",
            email="race-user@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Race Address",
        )

    def test_pay_wins_when_committed_before_cancel(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("30.00"),
            total_price=Decimal("30.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=order.pk)
            mark_order_paid(locked)

        with self.assertRaises(OrderNotCancelableError):
            cancel_order(order.pk)

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)

    def test_cancel_wins_when_committed_before_pay(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("30.00"),
            total_price=Decimal("30.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        cancel_order(order.pk)

        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=order.pk)
            with self.assertRaises(OrderStatusTransitionError):
                mark_order_paid(locked)

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)

    def test_mysql_supports_row_locks_used_by_cancel(self):
        self.assertEqual(connection.vendor, "mysql")


class OrderAdminGuardTest(TestCase):
    def setUp(self):
        from django.contrib.admin.sites import AdminSite

        self.user = User.objects.create_superuser(
            username="admin-guard",
            email="admin-guard@example.com",
            password="AdminPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Admin Guard",
        )
        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("10.00"),
            total_price=Decimal("10.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        self.model_admin = OrderAdmin(Order, AdminSite())

    def test_status_is_readonly_in_django_admin(self):
        self.assertIn(
            "status",
            self.model_admin.get_readonly_fields(None, self.order),
        )

    def test_admin_delete_blocked_when_payment_exists(self):
        Payment.objects.create(
            order=self.order,
            amount=self.order.total_price,
            gateway=Payment.Gateway.ZARINPAL,
            authority="A-ADMIN-DEL",
            status=Payment.Status.PENDING,
        )
        request = type("Req", (), {"user": self.user})()
        self.assertFalse(
            self.model_admin.has_delete_permission(request, self.order)
        )
