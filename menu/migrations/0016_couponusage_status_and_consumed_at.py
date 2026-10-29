
from django.db import migrations, models


def forwards_coupon_usage_status(apps, schema_editor):
    """
    Map legacy CouponUsage rows onto the reservation lifecycle.

    Historical evidence (git):
    - Before Oct 2026, ApplyCouponSerializer created CouponUsage rows
      without an order when a coupon was applied to a cart. Those rows
      blocked reuse and counted toward max_usage.
    - Checkout later attached an order to the same unique
      (coupon, customer) row.
    - Order FK uses SET_NULL, so deleting an order could leave
      order_id=NULL while the usage row remained.

    Therefore order_id=NULL is treated as historical consumption /
    claim, not as disposable orphan data.
    """
    CouponUsage = apps.get_model("menu", "CouponUsage")
    Order = apps.get_model("menu", "Order")

    for usage in CouponUsage.objects.all().iterator():
        if usage.order_id is None:
            usage.status = "consumed"
            if usage.consumed_at is None:
                usage.consumed_at = usage.used_at
            usage.save(update_fields=["status", "consumed_at"])
            continue

        order_status = (
            Order.objects
            .filter(pk=usage.order_id)
            .values_list("status", flat=True)
            .first()
        )

        if order_status == "p":
            usage.status = "consumed"
            if usage.consumed_at is None:
                usage.consumed_at = usage.used_at
            usage.save(update_fields=["status", "consumed_at"])
            continue

        if order_status == "C":
            # Canceled unpaid orders must not keep an active reservation.
            usage.delete()
            continue

        if order_status == "u":
            usage.status = "reserved"
            usage.consumed_at = None
            usage.save(update_fields=["status", "consumed_at"])
            continue

        # Missing / unexpected order: preserve as consumed history.
        usage.status = "consumed"
        if usage.consumed_at is None:
            usage.consumed_at = usage.used_at
        usage.save(update_fields=["status", "consumed_at"])


def backwards_coupon_usage_status(apps, schema_editor):
    # Schema reverse drops status/consumed_at; no data restore needed.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("menu", "0015_cart_guest_token"),
    ]

    operations = [
        migrations.AddField(
            model_name="couponusage",
            name="status",
            field=models.CharField(
                choices=[
                    ("reserved", "Reserved"),
                    ("consumed", "Consumed"),
                ],
                db_index=True,
                default="reserved",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="couponusage",
            name="consumed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddIndex(
            model_name="couponusage",
            index=models.Index(
                fields=["coupon", "status"],
                name="menu_coupon_coupon__b74648_idx",
            ),
        ),
        migrations.RunPython(
            forwards_coupon_usage_status,
            backwards_coupon_usage_status,
        ),
    ]
