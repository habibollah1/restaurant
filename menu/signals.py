
from django.db.models.signals import post_save, pre_delete, pre_save
from django.dispatch import receiver

from .coupons import consume_coupon_for_order, release_coupon_for_order
from .models import Order


@receiver(pre_save, sender=Order)
def store_previous_order_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_status = None
        return

    previous_status = (
        Order.objects
        .filter(pk=instance.pk)
        .values_list("status", flat=True)
        .first()
    )
    instance._previous_status = previous_status


@receiver(post_save, sender=Order)
def sync_coupon_lifecycle_with_order_status(sender, instance, **kwargs):
    previous_status = getattr(instance, "_previous_status", None)

    if previous_status == instance.status:
        return

    if instance.status == Order.STATUS_ORDER_PAID:
        consume_coupon_for_order(instance)
        return

    if instance.status == Order.STATUS_ORDER_CANCELED:
        # Only unpaid/canceled flow releases; consume_coupon never reopens.
        release_coupon_for_order(instance)


@receiver(pre_delete, sender=Order)
def release_coupon_before_order_delete(sender, instance, **kwargs):
    """
    Avoid orphan reserved rows after order deletion (FK is SET_NULL).
    Consumed usages are intentionally kept by release_coupon_for_order.
    """
    release_coupon_for_order(instance)
