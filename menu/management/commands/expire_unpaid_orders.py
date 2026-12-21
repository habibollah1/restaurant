from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from menu.models import Order
from menu.order_status import OrderNotCancelableError, cancel_order


class Command(BaseCommand):
    """
    Cancel unpaid orders that are older than the payment TTL and have no
    pending or successful payment.

    ``cancel_order`` re-checks payment rows under lock. Reservation release
    stays in the order-status signal. This command does not delete
    CouponUsage rows itself and does not query the payment gateway.
    """

    help = (
        "Cancel unpaid orders at least COUPON_RESERVATION_TTL_MINUTES old "
        "when no pending or successful payment exists."
    )

    def handle(self, *args, **options):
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

        for order_id in order_ids:
            try:
                cancel_order(order_id)
            except OrderNotCancelableError as exc:
                skipped += 1
                self.stdout.write(
                    f"skipped order {order_id}: {exc}"
                )
                continue
            except Exception as exc:
                errors += 1
                self.stderr.write(
                    f"error order {order_id}: {exc}"
                )
                continue

            canceled += 1
            self.stdout.write(f"canceled order {order_id}")

        summary = (
            f"canceled={canceled} skipped={skipped} errors={errors}"
        )
        if errors:
            raise CommandError(summary)

        self.stdout.write(summary)
