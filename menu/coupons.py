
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


def attached_cart_coupon_issue(cart, subtotal):
    """
    Return a user-facing reason when an attached cart coupon cannot be used.

    This is a read-only display check. It does not detach the coupon or
    change reservations. Checkout still validates independently.
    """
    coupon = cart.coupon
    if coupon is None:
        return None

    now = timezone.now()

    if not coupon.active:
        return 'این کوپن دیگر فعال نیست و تخفیف آن در مبلغ سبد لحاظ نشده است.'

    if coupon.start_date > now:
        return 'این کوپن هنوز فعال نشده است و تخفیف آن در مبلغ سبد لحاظ نشده است.'

    if coupon.expiration_date < now:
        return 'اعتبار این کوپن به پایان رسیده است و تخفیف آن در مبلغ سبد لحاظ نشده است.'

    if cart.customer_id and customer_has_blocking_coupon_usage(coupon, cart.customer):
        return (
            'شما قبلاً از این کوپن استفاده کرده‌اید یا رزرو فعالی دارید. '
            'تخفیف آن در مبلغ سبد لحاظ نشده است.'
        )

    if coupon.max_usage > 0 and count_active_coupon_holds(coupon) >= coupon.max_usage:
        return 'ظرفیت استفاده از این کوپن پر شده است و تخفیف آن در مبلغ سبد لحاظ نشده است.'

    if subtotal < coupon.minimum_purchase:
        return (
            'مبلغ خرید شما به حداقل مبلغ لازم برای استفاده از این کوپن نرسیده است '
            'و تخفیف آن در مبلغ سبد لحاظ نشده است.'
        )

    return None


@transaction.atomic
def reserve_coupon_for_order(coupon, customer, order):
    """
    Reserve a coupon for a newly created unpaid order.

    Active reservations count toward max_usage. Idempotent when the same
    order already holds the reservation.
    """
    locked_coupon = Coupon.objects.select_for_update().get(pk=coupon.pk)

    now = timezone.now()
    if not locked_coupon.active:
        raise ValidationError("This coupon is no longer active.")
    if locked_coupon.start_date > now or locked_coupon.expiration_date < now:
        raise ValidationError("This coupon is expired or not yet active.")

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
