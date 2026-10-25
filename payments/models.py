from django.db import models


class Payment(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پرداخت"
        SUCCESS = "success", "موفق"
        FAILED = "failed", "ناموفق"
        CANCELED = "canceled", "لغوشده"
        DUPLICATE = "duplicate", "تکراری"

    class Gateway(models.TextChoices):
        ZARINPAL = "zarinpal", "زرین‌پال"

    order = models.ForeignKey(
        "menu.Order",
        on_delete=models.PROTECT,
        related_name="payments",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    gateway = models.CharField(
        max_length=20,
        choices=Gateway.choices,
        default=Gateway.ZARINPAL,
    )

    authority = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True,
    )

    ref_id = models.CharField(
        max_length=64,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    verified_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    failure_message = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["order", "status"]),
        ]

    def __str__(self):
        return f"Payment #{self.pk} - {self.status}"