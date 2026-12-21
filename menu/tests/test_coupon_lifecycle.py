
from decimal import Decimal
from threading import Thread
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIRequestFactory

from menu.coupons import (
    consume_coupon_for_order,
    count_active_coupon_holds,
    release_coupon_for_order,
    reserve_coupon_for_order,
)
from menu.models import (
    Cart,
    CartItem,
    Category,
    Coupon,
    CouponUsage,
    Customer,
    Food,
    Order,
)
from menu.serializers import OrderCreateSerializer
from payments.models import Payment
from payments.services import process_callback


User = get_user_model()


class CouponLifecycleUnitTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="coupon_life_user",
            email="coupon_life@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Lifecycle Address",
        )
        self.coupon = Coupon.objects.create(
            code="LIFE10",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
            max_usage=2,
            active=True,
        )
        self.order = Order.objects.create(
            customer=self.customer,
            coupon=self.coupon,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("10.00"),
            total_price=Decimal("90"),
            status=Order.STATUS_ORDER_UNPAID,
        )

    def test_reserve_creates_reserved_usage(self):
        usage = reserve_coupon_for_order(
            coupon=self.coupon,
            customer=self.customer,
            order=self.order,
        )

        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)
        self.assertEqual(usage.order_id, self.order.pk)
        self.assertIsNone(usage.consumed_at)
        self.assertEqual(count_active_coupon_holds(self.coupon), 1)

    def test_reserve_is_idempotent_for_same_order(self):
        first = reserve_coupon_for_order(
            self.coupon, self.customer, self.order
        )
        second = reserve_coupon_for_order(
            self.coupon, self.customer, self.order
        )

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(
            CouponUsage.objects.filter(coupon=self.coupon).count(),
            1,
        )

    def test_consume_converts_reservation_once(self):
        reserve_coupon_for_order(self.coupon, self.customer, self.order)

        first = consume_coupon_for_order(self.order)
        second = consume_coupon_for_order(self.order)

        first.refresh_from_db()
        self.assertEqual(first.status, CouponUsage.Status.CONSUMED)
        self.assertIsNotNone(first.consumed_at)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(
            CouponUsage.objects.filter(
                coupon=self.coupon,
                status=CouponUsage.Status.CONSUMED,
            ).count(),
            1,
        )

    def test_release_removes_reservation_but_not_consumed(self):
        reserve_coupon_for_order(self.coupon, self.customer, self.order)

        self.assertTrue(release_coupon_for_order(self.order))
        self.assertFalse(
            CouponUsage.objects.filter(order=self.order).exists()
        )
        self.assertFalse(release_coupon_for_order(self.order))

        reserve_coupon_for_order(self.coupon, self.customer, self.order)
        consume_coupon_for_order(self.order)

        self.assertFalse(release_coupon_for_order(self.order))
        self.assertTrue(
            CouponUsage.objects.filter(
                order=self.order,
                status=CouponUsage.Status.CONSUMED,
            ).exists()
        )

    def test_order_paid_signal_consumes_reservation(self):
        reserve_coupon_for_order(self.coupon, self.customer, self.order)

        self.order.status = Order.STATUS_ORDER_PAID
        self.order.save(update_fields=["status"])

        usage = CouponUsage.objects.get(order=self.order)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.assertIsNotNone(usage.consumed_at)

    def test_order_canceled_signal_releases_reservation(self):
        reserve_coupon_for_order(self.coupon, self.customer, self.order)

        self.order.status = Order.STATUS_ORDER_CANCELED
        self.order.save(update_fields=["status"])

        self.assertFalse(
            CouponUsage.objects.filter(order=self.order).exists()
        )

    def test_canceling_paid_order_does_not_release_consumption(self):
        reserve_coupon_for_order(self.coupon, self.customer, self.order)
        self.order.status = Order.STATUS_ORDER_PAID
        self.order.save(update_fields=["status"])

        self.order.status = Order.STATUS_ORDER_CANCELED
        self.order.save(update_fields=["status"])

        usage = CouponUsage.objects.get(coupon=self.coupon)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.assertEqual(usage.order_id, self.order.pk)

    def test_legacy_null_order_usage_still_blocks_customer_reuse(self):
        """
        Historical cart-apply rows had order=NULL. After migration they are
        CONSUMED; runtime should keep blocking the same customer.
        """
        CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
            order=None,
            status=CouponUsage.Status.CONSUMED,
            consumed_at=timezone.now(),
        )

        other_order = Order.objects.create(
            customer=self.customer,
            coupon=self.coupon,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("10.00"),
            total_price=Decimal("90"),
            status=Order.STATUS_ORDER_UNPAID,
        )

        with self.assertRaises(ValidationError):
            reserve_coupon_for_order(
                self.coupon, self.customer, other_order
            )

    def test_reserve_rejects_inactive_coupon_under_lock(self):
        self.coupon.active = False
        self.coupon.save(update_fields=["active"])

        with self.assertRaises(ValidationError) as ctx:
            reserve_coupon_for_order(
                self.coupon, self.customer, self.order
            )

        self.assertIn("no longer active", str(ctx.exception.detail))
        self.assertFalse(
            CouponUsage.objects.filter(coupon=self.coupon).exists()
        )

    def test_reserve_rejects_expired_coupon_under_lock(self):
        self.coupon.expiration_date = timezone.now() - timezone.timedelta(days=1)
        self.coupon.save(update_fields=["expiration_date"])

        with self.assertRaises(ValidationError) as ctx:
            reserve_coupon_for_order(
                self.coupon, self.customer, self.order
            )

        self.assertIn("expired", str(ctx.exception.detail).lower())
        self.assertFalse(
            CouponUsage.objects.filter(coupon=self.coupon).exists()
        )


class CouponCheckoutReservationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="checkout_reserve_user",
            email="checkout_reserve@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Checkout Reserve Address",
        )
        self.category = Category.objects.create(name="Checkout Reserve Cat")
        self.food = Food.objects.create(
            category=self.category,
            name="Checkout Reserve Food",
            price=Decimal("100.00"),
            discount_percent=0,
        )
        self.cart = Cart.objects.create(customer=self.customer)
        CartItem.objects.create(cart=self.cart, food=self.food, quantity=1)

        self.factory = APIRequestFactory()
        self.request = self.factory.post("/")
        self.request.user = self.user

    def test_checkout_reserves_coupon_without_consuming(self):
        coupon = Coupon.objects.create(
            code="RESERVECHK",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
            max_usage=5,
            active=True,
        )
        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = OrderCreateSerializer(
            data={"cart_id": self.cart.id},
            context={"request": self.request},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = serializer.save()

        usage = CouponUsage.objects.get(coupon=coupon, customer=self.customer)
        self.assertEqual(usage.order_id, order.pk)
        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)
        self.assertIsNone(usage.consumed_at)
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)


class PaymentCouponIntegrationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="pay_coupon_user",
            email="pay_coupon@example.com",
            password="TestPassword123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Pay Coupon Address",
        )
        self.coupon = Coupon.objects.create(
            code="PAYCOUPON",
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
            max_usage=1,
            active=True,
        )
        self.order = Order.objects.create(
            customer=self.customer,
            coupon=self.coupon,
            subtotal=Decimal("200.00"),
            discount_amount=Decimal("20.00"),
            total_price=Decimal("180"),
            status=Order.STATUS_ORDER_UNPAID,
        )
        reserve_coupon_for_order(self.coupon, self.customer, self.order)
        self.payment = Payment.objects.create(
            order=self.order,
            amount=Decimal("180"),
            authority="ACOUPOON001",
            status=Payment.Status.PENDING,
        )

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_successful_payment_consumes_coupon_once(self, mock_verify):
        mock_verify.return_value = {
            "code": 100,
            "ref_id": "REF-COUPON-1",
            "message": "ok",
        }

        first = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )
        second = process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        usage = CouponUsage.objects.get(order=self.order)
        self.order.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(first["result"], "success")
        self.assertEqual(second["result"], "success")
        self.assertEqual(self.payment.status, Payment.Status.SUCCESS)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.assertEqual(
            CouponUsage.objects.filter(
                coupon=self.coupon,
                status=CouponUsage.Status.CONSUMED,
            ).count(),
            1,
        )

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_failed_payment_keeps_reservation(self, mock_verify):
        mock_verify.return_value = {
            "code": -51,
            "ref_id": None,
            "message": "failed",
        }

        process_callback(
            authority=self.payment.authority,
            gateway_status="OK",
        )

        usage = CouponUsage.objects.get(order=self.order)
        self.order.refresh_from_db()

        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)
        self.assertEqual(self.order.status, Order.STATUS_ORDER_UNPAID)

    @patch("payments.services.ZarinpalGateway.verify_payment")
    def test_verify_timeout_keeps_reservation(self, mock_verify):
        from payments.gateways.zarinpal import ZarinpalTimeoutError
        from payments.services import PaymentVerificationError

        mock_verify.side_effect = ZarinpalTimeoutError("timeout")

        with self.assertRaises(PaymentVerificationError):
            process_callback(
                authority=self.payment.authority,
                gateway_status="OK",
            )

        usage = CouponUsage.objects.get(order=self.order)
        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)


class CouponCapacityConcurrencyTests(TransactionTestCase):

    def setUp(self):
        self.category = Category.objects.create(name="Capacity Cat")
        self.food = Food.objects.create(
            category=self.category,
            name="Capacity Food",
            price=Decimal("50.00"),
            discount_percent=0,
        )
        self.coupon = Coupon.objects.create(
            code="CAP1",
            discount=Decimal("5.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
            max_usage=1,
            active=True,
        )

        self.users = []
        self.customers = []
        self.orders = []
        for index in range(2):
            user = User.objects.create_user(
                username=f"cap_user_{index}",
                email=f"cap_user_{index}@example.com",
                password="TestPassword123!",
            )
            customer = Customer.objects.create(
                user=user,
                address=f"Capacity Address {index}",
            )
            order = Order.objects.create(
                customer=customer,
                coupon=self.coupon,
                subtotal=Decimal("50.00"),
                discount_amount=Decimal("5.00"),
                total_price=Decimal("45"),
                status=Order.STATUS_ORDER_UNPAID,
            )
            self.users.append(user)
            self.customers.append(customer)
            self.orders.append(order)

    def test_last_capacity_allows_only_one_reservation(self):
        results = []
        errors = []

        def attempt(customer, order):
            close_old_connections()
            try:
                usage = reserve_coupon_for_order(
                    self.coupon, customer, order
                )
                results.append(usage.pk)
            except ValidationError as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        threads = [
            Thread(
                target=attempt,
                args=(self.customers[0], self.orders[0]),
            ),
            Thread(
                target=attempt,
                args=(self.customers[1], self.orders[1]),
            ),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertEqual(count_active_coupon_holds(self.coupon), 1)
