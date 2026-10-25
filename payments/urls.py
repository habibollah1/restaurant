from django.urls import path
from .views import StartPaymentView, PaymentCallbackView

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
]