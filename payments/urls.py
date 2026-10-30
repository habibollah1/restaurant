from django.urls import path
from .views import (
    PaymentCallbackView,
    PaymentStatusView,
    StartPaymentView,
)

urlpatterns = [
    path(
        "start/",
        StartPaymentView.as_view(),
        name="payment-start",
    ),
    path(
        "callback/",
        PaymentCallbackView.as_view(),
        name="payment-callback",
    ),
    path(
        "status/",
        PaymentStatusView.as_view(),
        name="payment-status",
    ),
]
