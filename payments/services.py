
from django.db import transaction

from menu.models import Order
from .models import Payment
from .gateways.zarinpal import ZarinpalGateway, ZarinpalError


class PaymentError(Exception):
    pass


class OrderNotFoundError(PaymentError):
    pass


class OrderAccessDeniedError(PaymentError):
    pass


class OrderNotPayableError(PaymentError):
    pass


class FreeOrderError(PaymentError):
    pass


class PaymentAlreadyCompletedError(PaymentError):
    pass


class PaymentInitializationInProgressError(PaymentError):
    pass


@transaction.atomic
def start_payment(order_id, user):
    try:
        order = (
            Order.objects
            .select_for_update()
            .get(pk=order_id)
        )
    except Order.DoesNotExist:
        raise OrderNotFoundError("Order does not exist.")

    if order.customer.user_id != user.id:
        raise OrderAccessDeniedError(
            "You do not have permission to pay for this order."
        )

    if order.status == "C":
        raise OrderNotPayableError(
            "Canceled orders cannot be paid."
        )

    if order.status == "p":
        raise PaymentAlreadyCompletedError(
            "This order has already been paid."
        )

    if Payment.objects.filter(
        order=order,
        status=Payment.Status.SUCCESS,
    ).exists():
        raise PaymentAlreadyCompletedError(
            "A successful payment already exists for this order."
        )

    if order.status != "u":
        raise OrderNotPayableError(
            "This order is not available for payment."
        )

    amount = order.total_price

    if amount <= 0:
        raise FreeOrderError(
            "This order does not require gateway payment."
        )

    pending_payment = Payment.objects.filter(
        order=order,
        status=Payment.Status.PENDING,
    ).first()

    if pending_payment:
        return pending_payment, False

    payment = Payment.objects.create(
        order=order,
        amount=amount,
        gateway=Payment.Gateway.ZARINPAL,
        status=Payment.Status.PENDING,
    )

    return payment, True


def initiate_payment(order_id, user, callback_url):
    payment, created = start_payment(order_id, user)

    if not created:
        if payment.authority:
            gateway = ZarinpalGateway()
            return {
                "payment": payment,
                "payment_url": gateway.start_pay_url + payment.authority,
            }

        raise PaymentInitializationInProgressError(
            "Payment initialization is already in progress."
        )

    gateway = ZarinpalGateway()

    try:
        result = gateway.request_payment(
            amount_toman=payment.amount,
            callback_url=callback_url,
            description=f"Payment for order #{payment.order_id}",
        )

    except ZarinpalError as exc:
        Payment.objects.filter(
            pk=payment.pk,
            status=Payment.Status.PENDING,
        ).update(
            status=Payment.Status.FAILED,
            failure_message=str(exc),
        )
        raise PaymentError(str(exc)) from exc

    with transaction.atomic():
        locked_payment = Payment.objects.select_for_update().get(
            pk=payment.pk
        )

        if locked_payment.status != Payment.Status.PENDING:
            raise PaymentError(
                "Payment status changed during initialization."
            )

        locked_payment.authority = result["authority"]
        locked_payment.save(update_fields=["authority"])

    return {
        "payment": locked_payment,
        "payment_url": result["payment_url"],
    }