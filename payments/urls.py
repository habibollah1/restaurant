from django.urls import path
from .views import StartPaymentView

urlpatterns = [
    path(
        "start/",
        StartPaymentView.as_view(),
        name="payment-start",
    ),
]