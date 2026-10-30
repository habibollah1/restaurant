"""Request/response serializers used for OpenAPI documentation of payment views."""

from rest_framework import serializers


class StartPaymentRequestSerializer(serializers.Serializer):
    order_id = serializers.IntegerField(
        help_text="ID of the authenticated customer's unpaid order.",
    )


class StartPaymentResponseSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField()
    order_id = serializers.IntegerField()
    amount = serializers.CharField(
        help_text="Payment amount as a decimal string.",
    )
    status = serializers.CharField()
    payment_url = serializers.URLField(
        help_text="Gateway redirect URL for the customer.",
    )


class PaymentDetailErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()


class PaymentCallbackResponseSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField()
    order_id = serializers.IntegerField()
    payment_status = serializers.CharField()
    result = serializers.CharField()
    message = serializers.CharField()
    ref_id = serializers.CharField(
        allow_null=True,
        required=False,
        help_text="Gateway reference id when verification succeeds.",
    )
