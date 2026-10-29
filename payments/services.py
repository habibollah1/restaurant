
from django.db import transaction
from django.utils import timezone

from menu.models import Order
from .models import Payment
from .gateways.zarinpal import (
    ZarinpalGateway,
    ZarinpalError,
    ZarinpalTimeoutError,
    ZarinpalConnectionError,
)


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


class PaymentNotFoundError(PaymentError):
    pass


class PaymentVerificationError(PaymentError):
    pass


def _mark_payment_unsuccessful(payment, *, status, message):
    with transaction.atomic():
        locked_payment = Payment.objects.select_for_update().get(
            pk=payment.pk
        )

        if locked_payment.status == Payment.Status.SUCCESS:
            return {
                "payment": locked_payment,
                "result": "success",
                "message": "Payment was already verified.",
            }

        if locked_payment.status == Payment.Status.DUPLICATE:
            return {
                "payment": locked_payment,
                "result": "duplicate",
                "message": (
                    "This payment requires duplicate-payment review."
                ),
            }

        if locked_payment.status in (
            Payment.Status.FAILED,
            Payment.Status.CANCELED,
        ):
            return {
                "payment": locked_payment,
                "result": (
                    "failed"
                    if locked_payment.status == Payment.Status.FAILED
                    else "canceled"
                ),
                "message": locked_payment.failure_message or message,
            }

        if locked_payment.status != Payment.Status.PENDING:
            raise PaymentVerificationError(
                "Payment status changed during verification."
            )

        locked_payment.status = status
        locked_payment.failure_message = str(message)
        locked_payment.save(
            update_fields=["status", "failure_message"]
        )

    result_name = (
        "failed" if status == Payment.Status.FAILED else "canceled"
    )
    return {
        "payment": locked_payment,
        "result": result_name,
        "message": str(message),
    }


def _finalize_successful_verification(payment, *, ref_id):
    if ref_id is None:
        raise PaymentVerificationError(
            "Gateway verification succeeded without a reference ID."
        )

    with transaction.atomic():
        locked_order = (
            Order.objects
            .select_for_update()
            .get(pk=payment.order_id)
        )

        locked_payment = Payment.objects.select_for_update().get(
            pk=payment.pk
        )

        if locked_payment.status == Payment.Status.SUCCESS:
            return {
                "payment": locked_payment,
                "result": "success",
                "message": "Payment was already verified.",
            }

        if locked_payment.status == Payment.Status.DUPLICATE:
            return {
                "payment": locked_payment,
                "result": "duplicate",
                "message": (
                    "This payment requires duplicate-payment review."
                ),
            }

        if locked_payment.status not in (
            Payment.Status.PENDING,
            Payment.Status.FAILED,
            Payment.Status.CANCELED,
        ):
            raise PaymentVerificationError(
                "Payment status changed during verification."
            )

        another_success_exists = Payment.objects.filter(
            order_id=locked_order.pk,
            status=Payment.Status.SUCCESS,
        ).exclude(
            pk=locked_payment.pk
        ).exists()

        order_not_payable = (
            locked_order.status != Order.STATUS_ORDER_UNPAID
        )

        locked_payment.ref_id = str(ref_id)
        locked_payment.verified_at = timezone.now()

        if another_success_exists or order_not_payable:
            locked_payment.status = Payment.Status.DUPLICATE
            locked_payment.failure_message = (
                "Gateway confirmed this payment, but the order "
                "was already paid or is no longer payable. "
                "Manual review and possible refund are required."
            )
            locked_payment.save(
                update_fields=[
                    "status",
                    "ref_id",
                    "verified_at",
                    "failure_message",
                ]
            )

            return {
                "payment": locked_payment,
                "result": "duplicate",
                "message": (
                    "Payment was received by the gateway but was not "
                    "applied to the order. Manual review is required."
                ),
            }

        locked_payment.status = Payment.Status.SUCCESS
        locked_payment.failure_message = ""
        locked_payment.save(
            update_fields=[
                "status",
                "ref_id",
                "verified_at",
                "failure_message",
            ]
        )

        locked_order.status = Order.STATUS_ORDER_PAID
        locked_order.save(update_fields=["status"])

    return {
        "payment": locked_payment,
        "result": "success",
        "message": "Payment successfully verified.",
    }


def _apply_verification_result(payment, verification, gateway_status):
    code = verification.get("code")
    ref_id = verification.get("ref_id")

    if code in (100, 101):
        return _finalize_successful_verification(
            payment,
            ref_id=ref_id,
        )

    message = verification.get("message") or (
        f"Gateway verification failed. Code: {code}"
    )

    if gateway_status == "OK":
        status = Payment.Status.FAILED
    else:
        status = Payment.Status.CANCELED

    return _mark_payment_unsuccessful(
        payment,
        status=status,
        message=message,
    )


def _verify_with_gateway(payment, authority):
    gateway = ZarinpalGateway()

    try:
        return gateway.verify_payment(
            amount_toman=payment.amount,
            authority=authority,
        )
    except (ZarinpalTimeoutError, ZarinpalConnectionError) as exc:
        raise PaymentVerificationError(
            "Payment verification outcome is unknown. "
            "Do not treat this payment as failed yet."
        ) from exc
    except ZarinpalError as exc:
        raise PaymentVerificationError(str(exc)) from exc


def _settle_existing_pending_payment(payment):
    """
    Determine the outcome of an existing pending Authority before
    creating a new payment request.

    Returns:
        ("paid", result) when gateway confirms payment
        ("unsuccessful", payment) when gateway reports definitive failure
        raises PaymentInitializationInProgressError when outcome is unknown
    """
    try:
        verification = _verify_with_gateway(payment, payment.authority)
    except PaymentVerificationError as exc:
        raise PaymentInitializationInProgressError(
            "Previous payment outcome is unknown. "
            "Do not retry automatically."
        ) from exc

    code = verification.get("code")

    if code in (100, 101):
        result = _finalize_successful_verification(
            payment,
            ref_id=verification.get("ref_id"),
        )
        return "paid", result

    message = verification.get("message") or (
        f"Gateway verification failed. Code: {code}"
    )
    settled = _mark_payment_unsuccessful(
        payment,
        status=Payment.Status.FAILED,
        message=message,
    )
    return "unsuccessful", settled["payment"]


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

    if order.status == Order.STATUS_ORDER_CANCELED:
        raise OrderNotPayableError(
            "Canceled orders cannot be paid."
        )

    if order.status == Order.STATUS_ORDER_PAID:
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

    if order.status != Order.STATUS_ORDER_UNPAID:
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


def _request_authority_for_payment(payment, callback_url):
    gateway = ZarinpalGateway()

    try:
        result = gateway.request_payment(
            amount_toman=payment.amount,
            callback_url=callback_url,
            description=f"Payment for order #{payment.order_id}",
        )

    except (ZarinpalTimeoutError, ZarinpalConnectionError,) as exc:
        Payment.objects.filter(
            pk=payment.pk,
            status=Payment.Status.PENDING,
        ).update(
            failure_message=str(exc),
        )

        raise PaymentInitializationInProgressError(
            "Payment initialization outcome is unknown. "
            "Do not retry automatically."
        ) from exc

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

        if locked_payment.authority:
            raise PaymentInitializationInProgressError(
                "Payment initialization is already in progress."
            )

        locked_payment.authority = result["authority"]
        locked_payment.save(update_fields=["authority"])

    return {
        "payment": locked_payment,
        "payment_url": result["payment_url"],
    }


def initiate_payment(order_id, user, callback_url):
    payment, created = start_payment(order_id, user)

    if not created:
        if not payment.authority:
            raise PaymentInitializationInProgressError(
                "Payment initialization is already in progress."
            )

        outcome, settled = _settle_existing_pending_payment(payment)

        if outcome == "paid":
            raise PaymentAlreadyCompletedError(
                "This order has already been paid."
            )

        # Previous Authority is definitively unsuccessful.
        # Create a fresh pending payment for a new request.
        payment, created = start_payment(order_id, user)
        if not created:
            if payment.authority:
                raise PaymentInitializationInProgressError(
                    "Payment initialization is already in progress."
                )
            raise PaymentInitializationInProgressError(
                "Previous payment outcome is unknown. "
                "Do not retry automatically."
            )

    return _request_authority_for_payment(payment, callback_url)


def process_callback(authority, gateway_status):
    if not authority:
        raise PaymentError("Authority is required.")

    if gateway_status not in ("OK", "NOK"):
        raise PaymentError("Invalid gateway status.")

    try:
        payment = Payment.objects.get(authority=authority)
    except Payment.DoesNotExist:
        raise PaymentNotFoundError("Payment does not exist.")

    if payment.status == Payment.Status.SUCCESS:
        return {
            "payment": payment,
            "result": "success",
            "message": "Payment was already verified.",
        }

    if payment.status == Payment.Status.DUPLICATE:
        return {
            "payment": payment,
            "result": "duplicate",
            "message": (
                "This payment requires duplicate-payment review."
            ),
        }

    # PENDING: normal path.
    # FAILED/CANCELED: still verify so a late successful gateway
    # confirmation can be recovered instead of leaving money orphaned.
    if payment.status not in (
        Payment.Status.PENDING,
        Payment.Status.FAILED,
        Payment.Status.CANCELED,
    ):
        raise PaymentVerificationError(
            "This payment is no longer pending."
        )

    verification = _verify_with_gateway(payment, authority)
    return _apply_verification_result(
        payment,
        verification,
        gateway_status,
    )
