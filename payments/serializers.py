"""Serializers for payment API request/response contracts and OpenAPI."""

from rest_framework import serializers


class StartPaymentRequestSerializer(serializers.Serializer):
    order_id = serializers.IntegerField(
        help_text="ID of the authenticated customer's unpaid order.",
    )


class StartPaymentResponseSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField()
    order_id = serializers.IntegerField()
    amount = serializers.CharField(
        help_text=(
            "Payment amount as a decimal string in toman "
            "(same unit as `Payment.amount`)."
        ),
    )
    status = serializers.CharField()
    payment_url = serializers.URLField(
        help_text="Gateway redirect URL for the customer.",
    )


class PaymentDetailErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()


class PaymentStatusQuerySerializer(serializers.Serializer):
    order_id = serializers.IntegerField(
        help_text="Order ID owned by the authenticated user.",
    )


class PaymentStatusResponseSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    order_status = serializers.CharField(
        help_text="Order status code from the order model.",
    )
    payment_status = serializers.CharField(
        help_text=(
            "Latest relevant payment status, or `none` when the order "
            "has no payments. Successful payments are preferred over "
            "newer pending/failed rows."
        ),
    )
    payment_id = serializers.IntegerField(
        allow_null=True,
        required=False,
    )
    amount = serializers.CharField(
        allow_null=True,
        required=False,
        help_text=(
            "Payment amount as a decimal string in toman, matching "
            "`Payment.amount` / order total storage. The Zarinpal gateway "
            "converts toman to rial only when calling the gateway API."
        ),
    )
    duplicate_review = serializers.BooleanField(
        help_text=(
            "True when a gateway-confirmed payment could not be applied "
            "to the order and needs manual review, including when an "
            "earlier successful payment is the preferred status."
        ),
    )
