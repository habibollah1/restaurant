import logging
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from menu.models import Order
from menu.order_status import OrderNotCancelableError, cancel_order

logger = logging.getLogger("menu.expire_unpaid_orders")

EXPIRE_UNPAID_ORDERS_LOCK = "parsian_expire_unpaid_orders"


class Command(BaseCommand):
    """
    Cancel unpaid orders that are older than the payment TTL.

    Before cancel, pending payments are resolved: authority-less rows are
    abandoned, and rows with an Authority are verified with Zarinpal so a
    paid gateway session is not canceled. Reservation release stays in the
    order-status signal. This command does not delete CouponUsage rows itself.

    A MySQL advisory lock keeps overlapping Production runs from canceling
    the same orders at the same time.
    """

    help = (
        "Cancel unpaid orders at least COUPON_RESERVATION_TTL_MINUTES old "
        "after resolving or abandoning stale pending payments."
    )

    def handle(self, *args, **options):
        if not self._acquire_lock():
            message = "skipped: expire_unpaid_orders is already running"
            logger.warning(message)
            self.stdout.write(message)
            return

        try:
            self._expire_orders()
        finally:
            self._release_lock()

    def _acquire_lock(self):
        if connection.vendor != "mysql":
            return True

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT GET_LOCK(%s, %s)",
                [EXPIRE_UNPAID_ORDERS_LOCK, 0],
            )
            row = cursor.fetchone()
        return bool(row and row[0] == 1)

    def _release_lock(self):
        if connection.vendor != "mysql":
            return

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT RELEASE_LOCK(%s)",
                [EXPIRE_UNPAID_ORDERS_LOCK],
            )

    def _expire_orders(self):
        now = timezone.now()
        cutoff = now - timedelta(
            minutes=settings.COUPON_RESERVATION_TTL_MINUTES
        )
        order_ids = list(
            Order.objects.filter(
                status=Order.STATUS_ORDER_UNPAID,
                datetime_created__lte=cutoff,
            )
            .order_by("pk")
            .values_list("pk", flat=True)
        )

        canceled = 0
        skipped = 0
        errors = 0

        from payments.services import resolve_stale_pending_for_expiry

        for order_id in order_ids:
            try:
                pending_outcome = resolve_stale_pending_for_expiry(order_id)
                if pending_outcome == "paid":
                    skipped += 1
                    message = (
                        f"skipped order {order_id}: settled by gateway verify"
                    )
                    logger.info(message)
                    self.stdout.write(message)
                    continue
                if pending_outcome == "blocked":
                    skipped += 1
                    message = (
                        f"skipped order {order_id}: "
                        "pending payment outcome unknown"
                    )
                    logger.info(message)
                    self.stdout.write(message)
                    continue

                cancel_order(order_id)
            except OrderNotCancelableError as exc:
                skipped += 1
                message = f"skipped order {order_id}: {exc}"
                logger.info(message)
                self.stdout.write(message)
                continue
            except Exception as exc:
                errors += 1
                message = f"error order {order_id}: {exc}"
                logger.exception(message)
                self.stderr.write(message)
                continue

            canceled += 1
            message = f"canceled order {order_id}"
            logger.info(message)
            self.stdout.write(message)

        summary = (
            f"canceled={canceled} skipped={skipped} errors={errors}"
        )
        if errors:
            logger.error("expire_unpaid_orders failed: %s", summary)
            raise CommandError(summary)

        logger.info("expire_unpaid_orders finished: %s", summary)
        self.stdout.write(summary)
