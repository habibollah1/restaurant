
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Coupon, CouponUsage


def count_active_coupon_holds(coupon):
    """Reservations and final consumptions both occupy coupon capacity."""
    return CouponUsage.objects.filter(
        coupon=coupon,
        status__in=[
            CouponUsage.Status.RESERVED,
            CouponUsage.Status.CONSUMED,
        ],
    ).count()


def customer_has_blocking_coupon_usage(coupon, customer):
    """
    True when the customer already holds this coupon as reserved or consumed.
    """
    return CouponUsage.objects.filter(
        coupon=coupon,
        customer=customer,
        status__in=[
            CouponUsage.Status.RESERVED,
            CouponUsage.Status.CONSUMED,
        ],
    ).exists()


@transaction.atomic
def reserve_coupon_for_order(coupon, customer, order):
    """
    Reserve a coupon for a newly created unpaid order.

    Active reservations count toward max_usage. Idempotent when the same
    order already holds the reservation.
    """
    locked_coupon = Coupon.objects.select_for_update().get(pk=coupon.pk)

    existing = (
        CouponUsage.objects
        .select_for_update()
        .filter(coupon=locked_coupon, customer=customer)
        .first()
    )

    if existing is not None:
        if existing.status == CouponUsage.Status.CONSUMED:
            raise ValidationError("This coupon has already been used.")

        if existing.status == CouponUsage.Status.RESERVED:
            if existing.order_id == order.pk:
                return existing

            if existing.order_id is not None:
                raise ValidationError(
                    "This coupon is already reserved for another order."
                )

            existing.order = order
            existing.save(update_fields=["order"])
            return existing

    if locked_coupon.max_usage > 0:
        if count_active_coupon_holds(locked_coupon) >= locked_coupon.max_usage:
            raise ValidationError("ظرفیت کوپن پر شده است.")

    return CouponUsage.objects.create(
        coupon=locked_coupon,
        customer=customer,
        order=order,
        status=CouponUsage.Status.RESERVED,
    )


@transaction.atomic
def consume_coupon_for_order(order):
    """
    Convert a reservation into final consumption after successful payment.

    Safe to call repeatedly for the same order.
    """
    usage = (
        CouponUsage.objects
        .select_for_update()
        .filter(order_id=order.pk)
        .first()
    )

    if usage is None:
        return None

    if usage.status == CouponUsage.Status.CONSUMED:
        return usage

    if usage.status != CouponUsage.Status.RESERVED:
        return usage

    usage.status = CouponUsage.Status.CONSUMED
    usage.consumed_at = timezone.now()
    usage.save(update_fields=["status", "consumed_at"])
    return usage


@transaction.atomic
def release_coupon_for_order(order):
    """
    Release a non-consumed reservation for a canceled/expired unpaid order.

    Consumed usages are never released. Idempotent when nothing remains.
    """
    usage = (
        CouponUsage.objects
        .select_for_update()
        .filter(order_id=order.pk)
        .first()
    )

    if usage is None:
        return False

    if usage.status == CouponUsage.Status.CONSUMED:
        return False

    usage.delete()
    return True
