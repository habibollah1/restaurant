from datetime import timedelta
from decimal import Decimal
from io import StringIO
from threading import Event, Thread
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import close_old_connections, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from menu.models import Coupon, CouponUsage, Customer, Order
from menu.order_status import cancel_order, mark_order_paid
from payments.models import Payment
from payments.services import process_callback


User = get_user_model()


@override_settings(COUPON_RESERVATION_TTL_MINUTES=30)
class ExpireUnpaidOrdersCommandTests(TestCase):
    def setUp(self):
        self.frozen_now = timezone.now()

    def _customer(self, username):
        user = User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="TestPassword123!",
        )
        return Customer.objects.create(
            user=user,
            address=f"{username} address",
        )

    def _coupon(self, code):
        return Coupon.objects.create(
            code=code,
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=self.frozen_now + timedelta(days=7),
            minimum_purchase=Decimal("0.00"),
            max_usage=0,
            active=True,
        )

    def _order(self, customer, *, coupon=None, status=Order.STATUS_ORDER_UNPAID):
        return Order.objects.create(
            customer=customer,
            coupon=coupon,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("10.00") if coupon else Decimal("0.00"),
            total_price=Decimal("90.00") if coupon else Decimal("100.00"),
            status=status,
        )

    def _reserve(self, coupon, customer, order, *, status=CouponUsage.Status.RESERVED):
        return CouponUsage.objects.create(
            coupon=coupon,
            customer=customer,
            order=order,
            status=status,
            consumed_at=(
                self.frozen_now
                if status == CouponUsage.Status.CONSUMED
                else None
            ),
        )

    def _age(self, order, created_at):
        Order.objects.filter(pk=order.pk).update(datetime_created=created_at)
        order.refresh_from_db()

    def _run(self, frozen_now=None):
        when = self.frozen_now if frozen_now is None else frozen_now
        stdout = StringIO()
        stderr = StringIO()
        with patch(
            "menu.management.commands.expire_unpaid_orders.timezone.now",
            return_value=when,
        ):
            call_command("expire_unpaid_orders", stdout=stdout, stderr=stderr)
        return stdout.getvalue(), stderr.getvalue()

    def test_old_unpaid_reservation_is_canceled_and_released(self):
        customer = self._customer("expire-old")
        coupon = self._coupon("EXPIREOLD")
        order = self._order(customer, coupon=coupon)
        usage = self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=31))

        stdout, stderr = self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertFalse(CouponUsage.objects.filter(pk=usage.pk).exists())
        self.assertIn(f"canceled order {order.pk}", stdout)
        self.assertEqual(stderr, "")

    def test_reservation_exactly_at_ttl_cutoff_is_canceled(self):
        customer = self._customer("expire-boundary")
        coupon = self._coupon("EXPIREEDGE")
        order = self._order(customer, coupon=coupon)
        self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=30))

        self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertFalse(CouponUsage.objects.filter(order=order).exists())

    def test_newer_reservation_is_kept(self):
        customer = self._customer("expire-fresh")
        coupon = self._coupon("EXPIREFRESH")
        order = self._order(customer, coupon=coupon)
        usage = self._reserve(coupon, customer, order)
        self._age(
            order,
            self.frozen_now - timedelta(minutes=30) + timedelta(seconds=1),
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        usage.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)
        self.assertIn("canceled=0 skipped=0 errors=0", stdout)
        self.assertEqual(stderr, "")

    def test_unpaid_order_without_coupon_is_canceled_after_ttl(self):
        customer = self._customer("expire-nocoupon")
        order = self._order(customer)
        self._age(order, self.frozen_now - timedelta(hours=2))

        stdout, stderr = self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(CouponUsage.objects.count(), 0)
        self.assertIn(f"canceled order {order.pk}", stdout)
        self.assertEqual(stderr, "")

    def test_consumed_usage_on_unpaid_order_is_kept_when_order_expires(self):
        customer = self._customer("expire-consumed")
        coupon = self._coupon("EXPIREUSED")
        order = self._order(customer, coupon=coupon)
        usage = self._reserve(
            coupon,
            customer,
            order,
            status=CouponUsage.Status.CONSUMED,
        )
        self._age(order, self.frozen_now - timedelta(hours=2))

        self._run()

        order.refresh_from_db()
        usage.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)

    def test_second_run_does_not_change_canceled_order(self):
        customer = self._customer("expire-twice")
        coupon = self._coupon("EXPIRETWICE")
        order = self._order(customer, coupon=coupon)
        self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=45))

        self._run()
        stdout, stderr = self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertFalse(CouponUsage.objects.filter(order=order).exists())
        self.assertIn("canceled=0 skipped=0 errors=0", stdout)
        self.assertEqual(stderr, "")

    def test_already_canceled_order_is_left_unchanged(self):
        customer = self._customer("expire-already")
        coupon = self._coupon("EXPIREALREADY")
        order = self._order(customer, coupon=coupon)
        self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=45))
        cancel_order(order.pk)

        stdout, stderr = self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertFalse(CouponUsage.objects.filter(order=order).exists())
        self.assertIn("canceled=0 skipped=0 errors=0", stdout)
        self.assertEqual(stderr, "")

    def test_paid_order_with_consumed_usage_is_left_unchanged(self):
        customer = self._customer("expire-paid")
        coupon = self._coupon("EXPIREPAID")
        order = self._order(
            customer,
            coupon=coupon,
            status=Order.STATUS_ORDER_PAID,
        )
        usage = self._reserve(
            coupon,
            customer,
            order,
            status=CouponUsage.Status.CONSUMED,
        )
        self._age(order, self.frozen_now - timedelta(hours=3))

        self._run()

        order.refresh_from_db()
        usage.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.assertIsNotNone(usage.consumed_at)

    def test_one_order_error_does_not_stop_the_others(self):
        failing_customer = self._customer("expire-fail")
        other_customer = self._customer("expire-other")
        failing_coupon = self._coupon("EXPIREFAIL")
        other_coupon = self._coupon("EXPIREOTHER")
        failing_order = self._order(failing_customer, coupon=failing_coupon)
        other_order = self._order(other_customer, coupon=other_coupon)
        failing_usage = self._reserve(
            failing_coupon,
            failing_customer,
            failing_order,
        )
        other_usage = self._reserve(
            other_coupon,
            other_customer,
            other_order,
        )
        self._age(failing_order, self.frozen_now - timedelta(minutes=40))
        self._age(other_order, self.frozen_now - timedelta(minutes=40))

        real_cancel = cancel_order

        def cancel_or_fail(order_id):
            if order_id == failing_order.pk:
                raise RuntimeError("simulated cancel failure")
            return real_cancel(order_id)

        stdout = StringIO()
        stderr = StringIO()
        with patch(
            "menu.management.commands.expire_unpaid_orders.timezone.now",
            return_value=self.frozen_now,
        ), patch(
            "menu.management.commands.expire_unpaid_orders.cancel_order",
            side_effect=cancel_or_fail,
        ):
            with self.assertRaises(CommandError):
                call_command(
                    "expire_unpaid_orders",
                    stdout=stdout,
                    stderr=stderr,
                )

        failing_order.refresh_from_db()
        other_order.refresh_from_db()
        failing_usage.refresh_from_db()
        self.assertEqual(failing_order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(failing_usage.status, CouponUsage.Status.RESERVED)
        self.assertEqual(other_order.status, Order.STATUS_ORDER_CANCELED)
        self.assertFalse(CouponUsage.objects.filter(pk=other_usage.pk).exists())
        self.assertIn(f"error order {failing_order.pk}", stderr.getvalue())
        self.assertIn("simulated cancel failure", stderr.getvalue())

    def test_only_the_expired_order_reservation_is_released(self):
        expired_customer = self._customer("expire-target")
        fresh_customer = self._customer("expire-neighbor")
        expired_coupon = self._coupon("EXPIREONE")
        fresh_coupon = self._coupon("KEEPONE")
        expired_order = self._order(expired_customer, coupon=expired_coupon)
        fresh_order = self._order(fresh_customer, coupon=fresh_coupon)
        expired_usage = self._reserve(
            expired_coupon,
            expired_customer,
            expired_order,
        )
        fresh_usage = self._reserve(
            fresh_coupon,
            fresh_customer,
            fresh_order,
        )
        self._age(expired_order, self.frozen_now - timedelta(minutes=50))
        self._age(fresh_order, self.frozen_now - timedelta(minutes=5))

        self._run()

        expired_order.refresh_from_db()
        fresh_order.refresh_from_db()
        fresh_usage.refresh_from_db()
        self.assertEqual(expired_order.status, Order.STATUS_ORDER_CANCELED)
        self.assertFalse(
            CouponUsage.objects.filter(pk=expired_usage.pk).exists()
        )
        self.assertEqual(fresh_order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(fresh_usage.status, CouponUsage.Status.RESERVED)
        self.assertEqual(fresh_usage.order_id, fresh_order.pk)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_expiry_settles_paid_pending_authority_instead_of_canceling(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "REF-EXPIRE-1",
            "message": "ok",
        }
        customer = self._customer("expire-callback")
        coupon = self._coupon("EXPIRECALL")
        order = self._order(customer, coupon=coupon)
        self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=35))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-CALLBACK",
            status=Payment.Status.PENDING,
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertIn(
            f"skipped order {order.pk}: settled by gateway verify",
            stdout,
        )
        self.assertEqual(stderr, "")
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(payment.status, Payment.Status.SUCCESS)
        usage = CouponUsage.objects.get(order=order)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_unpaid_order_with_unknown_pending_payment_is_not_canceled(
        self,
        mock_verify,
    ):
        from payments.gateways.zarinpal import ZarinpalTimeoutError

        mock_verify.side_effect = ZarinpalTimeoutError("verify timed out")
        customer = self._customer("expire-pending-nocoupon")
        order = self._order(customer)
        self._age(order, self.frozen_now - timedelta(minutes=40))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-PENDING-NC",
            status=Payment.Status.PENDING,
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertIn(
            f"skipped order {order.pk}: pending payment outcome unknown",
            stdout,
        )
        self.assertEqual(stderr, "")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_expiry_cancels_after_failed_pending_authority(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "not paid",
        }
        customer = self._customer("expire-failed-pending")
        coupon = self._coupon("EXPIREFAIL")
        order = self._order(customer, coupon=coupon)
        usage = self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=40))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-FAILED",
            status=Payment.Status.PENDING,
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(payment.status, Payment.Status.FAILED)
        self.assertFalse(CouponUsage.objects.filter(pk=usage.pk).exists())
        self.assertIn(f"canceled order {order.pk}", stdout)
        self.assertEqual(stderr, "")

    def test_expiry_cancels_authorityless_pending_and_releases_coupon(self):
        customer = self._customer("expire-no-auth")
        coupon = self._coupon("EXPIRENOAUTH")
        order = self._order(customer, coupon=coupon)
        usage = self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=40))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority=None,
            status=Payment.Status.PENDING,
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(payment.status, Payment.Status.FAILED)
        self.assertFalse(CouponUsage.objects.filter(pk=usage.pk).exists())
        self.assertIn(f"canceled order {order.pk}", stdout)
        self.assertEqual(stderr, "")

    def test_paid_order_without_coupon_is_left_unchanged(self):
        customer = self._customer("expire-paid-nocoupon")
        order = self._order(customer, status=Order.STATUS_ORDER_PAID)
        self._age(order, self.frozen_now - timedelta(hours=3))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-PAID-NC",
            status=Payment.Status.SUCCESS,
        )

        self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(payment.status, Payment.Status.SUCCESS)

    def test_success_payment_on_unpaid_order_is_not_expired(self):
        customer = self._customer("expire-success-unpaid")
        order = self._order(customer)
        self._age(order, self.frozen_now - timedelta(hours=2))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-SUCCESS-UNPAID",
            status=Payment.Status.SUCCESS,
        )

        stdout, stderr = self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertEqual(payment.status, Payment.Status.SUCCESS)
        self.assertIn(f"skipped order {order.pk}", stdout)
        self.assertEqual(stderr, "")

    def test_failed_payment_does_not_block_expiry(self):
        customer = self._customer("expire-failed")
        order = self._order(customer)
        self._age(order, self.frozen_now - timedelta(hours=2))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-FAILED",
            status=Payment.Status.FAILED,
        )

        self._run()

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(payment.status, Payment.Status.FAILED)

    def test_second_run_on_expired_order_without_coupon_is_idempotent(self):
        customer = self._customer("expire-twice-nocoupon")
        order = self._order(customer)
        self._age(order, self.frozen_now - timedelta(minutes=45))

        self._run()
        stdout, stderr = self._run()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertIn("canceled=0 skipped=0 errors=0", stdout)
        self.assertEqual(stderr, "")

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_late_success_callback_after_expiry_does_not_pay_canceled_order(
        self,
        mock_verify,
    ):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "REF-LATE-EXPIRE",
            "message": "ok",
        }
        customer = self._customer("expire-late-callback")
        coupon = self._coupon("EXPIRELATE")
        order = self._order(customer, coupon=coupon)
        usage = self._reserve(coupon, customer, order)
        self._age(order, self.frozen_now - timedelta(minutes=40))
        payment = Payment.objects.create(
            order=order,
            amount=order.total_price,
            authority="A-EXPIRE-LATE",
            status=Payment.Status.FAILED,
        )

        self._run()
        result = process_callback(payment.authority, "OK")

        order.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_CANCELED)
        self.assertEqual(payment.status, Payment.Status.DUPLICATE)
        self.assertEqual(result["result"], "duplicate")
        self.assertFalse(CouponUsage.objects.filter(pk=usage.pk).exists())

    def test_overlapping_run_is_skipped_while_advisory_lock_is_held(self):
        from django.db import connections

        from menu.management.commands.expire_unpaid_orders import (
            EXPIRE_UNPAID_ORDERS_LOCK,
        )

        customer = self._customer("expire-overlap")
        order = self._order(customer)
        self._age(order, self.frozen_now - timedelta(hours=2))

        holder = connections.create_connection("default")
        try:
            with holder.cursor() as cursor:
                cursor.execute(
                    "SELECT GET_LOCK(%s, %s)",
                    [EXPIRE_UNPAID_ORDERS_LOCK, 0],
                )
                acquired = cursor.fetchone()[0]
            self.assertEqual(acquired, 1)

            stdout, stderr = self._run()
        finally:
            with holder.cursor() as cursor:
                cursor.execute(
                    "SELECT RELEASE_LOCK(%s)",
                    [EXPIRE_UNPAID_ORDERS_LOCK],
                )
            holder.close()

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertIn("already running", stdout)
        self.assertEqual(stderr, "")


@override_settings(COUPON_RESERVATION_TTL_MINUTES=30)
class ExpireUnpaidOrderLockTests(TransactionTestCase):
    """
    Row-lock race against mark_order_paid.

    The holder keeps the order lock, marks the order paid, then commits.
    expire_unpaid_orders can only lock the row after that commit, so
    cancel_order observes a paid order.
    """

    def test_payment_holding_order_lock_prevents_expiry_cancel(self):
        frozen_now = timezone.now()
        user = User.objects.create_user(
            username="expire-lock",
            email="expire-lock@example.com",
            password="TestPassword123!",
        )
        customer = Customer.objects.create(
            user=user,
            address="Lock address",
        )
        coupon = Coupon.objects.create(
            code="EXPIRELOCK",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
            expiration_date=frozen_now + timedelta(days=2),
            max_usage=1,
            active=True,
        )
        order = Order.objects.create(
            customer=customer,
            coupon=coupon,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("10.00"),
            total_price=Decimal("90.00"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        usage = CouponUsage.objects.create(
            coupon=coupon,
            customer=customer,
            order=order,
            status=CouponUsage.Status.RESERVED,
        )
        Order.objects.filter(pk=order.pk).update(
            datetime_created=frozen_now - timedelta(minutes=31)
        )

        lock_held = Event()
        resolve_entered = Event()
        allow_payment = Event()
        command_finished = Event()
        command_errors = []
        command_stdout = StringIO()

        def pay_under_lock():
            close_old_connections()
            try:
                with transaction.atomic():
                    locked_order = (
                        Order.objects.select_for_update().get(pk=order.pk)
                    )
                    lock_held.set()
                    if not allow_payment.wait(10):
                        raise TimeoutError("payment was not released")
                    mark_order_paid(locked_order)
            finally:
                close_old_connections()

        def run_expiry():
            close_old_connections()
            from payments.services import resolve_stale_pending_for_expiry as real_resolve

            def resolve_after_signal(order_id):
                resolve_entered.set()
                return real_resolve(order_id)

            try:
                with patch(
                    "menu.management.commands.expire_unpaid_orders.timezone.now",
                    return_value=frozen_now,
                ), patch(
                    "payments.services.resolve_stale_pending_for_expiry",
                    side_effect=resolve_after_signal,
                ):
                    call_command(
                        "expire_unpaid_orders",
                        stdout=command_stdout,
                        stderr=StringIO(),
                    )
            except Exception as exc:
                command_errors.append(exc)
            finally:
                command_finished.set()
                close_old_connections()

        holder = Thread(target=pay_under_lock)
        holder.start()
        self.assertTrue(lock_held.wait(10))

        worker = Thread(target=run_expiry)
        worker.start()
        self.assertTrue(resolve_entered.wait(10))
        allow_payment.set()
        holder.join(15)
        self.assertTrue(command_finished.wait(15))
        worker.join(5)

        self.assertFalse(holder.is_alive())
        self.assertFalse(worker.is_alive())
        self.assertEqual(command_errors, [])
        self.assertIn(
            "settled by gateway verify",
            command_stdout.getvalue(),
        )

        order.refresh_from_db()
        usage.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
