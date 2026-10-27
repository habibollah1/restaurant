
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
                "payment_url": (
                    gateway.start_pay_url + payment.authority
                ),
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

        locked_payment.authority = result["authority"]
        locked_payment.save(update_fields=["authority"])

    return {
        "payment": locked_payment,
        "payment_url": result["payment_url"],
    }


def process_callback(authority, gateway_status):
    if not authority:
        raise PaymentError("Authority is required.")

    if gateway_status not in ("OK", "NOK"):
        raise PaymentError("Invalid gateway status.")

    try:
        payment = Payment.objects.get(authority=authority)
    except Payment.DoesNotExist:
        raise PaymentNotFoundError("Payment does not exist.")

    # Callback تکراری برای پرداخت موفق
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

    if payment.status != Payment.Status.PENDING:
        raise PaymentVerificationError(
            "This payment is no longer pending."
        )

    gateway = ZarinpalGateway()

    # حتی اگر مرورگر Status=NOK فرستاده باشد،
    # نتیجه نهایی را از خود زرین‌پال استعلام می‌کنیم.
    try:
        verification = gateway.verify_payment(
            amount_toman=payment.amount,
            authority=authority,
        )
    except ZarinpalError as exc:
        raise PaymentVerificationError(str(exc)) from exc

    code = verification.get("code")
    ref_id = verification.get("ref_id")

    # کدهای 100 و 101 نشان‌دهنده تأیید یا تأیید قبلی هستند.
    if code not in (100, 101):
        message = verification.get("message") or (
            f"Gateway verification failed. Code: {code}"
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

            if locked_payment.status != Payment.Status.PENDING:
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

                raise PaymentVerificationError(
                    "Payment status changed during verification."
                )

            if gateway_status == "OK":
                locked_payment.status = Payment.Status.FAILED
            else:
                locked_payment.status = Payment.Status.CANCELED

            locked_payment.failure_message = str(message)

            locked_payment.save(
                update_fields=["status", "failure_message"]
            )

        return {
            "payment": locked_payment,
            "result": (
                "failed" if gateway_status == "OK" else "canceled"
            ),
            "message": str(message),
        }

    if ref_id is None:
        raise PaymentVerificationError(
            "Gateway verification succeeded without a reference ID."
        )

    # ثبت نتیجه نهایی؛ ابتدا سفارش و سپس پرداخت قفل می‌شوند.
    with transaction.atomic():
        locked_order = (
            Order.objects
            .select_for_update()
            .get(pk=payment.order_id)
        )

        locked_payment = Payment.objects.select_for_update().get(
            pk=payment.pk
        )

        # اگر Callback دیگری همین پرداخت را تأیید کرده باشد.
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

        if locked_payment.status != Payment.Status.PENDING:
            raise PaymentVerificationError(
                "Payment status changed during verification."
            )

        # بررسی وجود پرداخت موفق دیگر برای همین سفارش
        another_success_exists = Payment.objects.filter(
            order_id=locked_order.pk,
            status=Payment.Status.SUCCESS,
        ).exclude(
            pk=locked_payment.pk
        ).exists()

        # سفارش باید هنوز در وضعیت پرداخت‌نشده باشد.
        order_not_payable = locked_order.status != "u"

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

        # اولین پرداخت معتبر سفارش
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

        locked_order.status = "p"
        locked_order.save(update_fields=["status"])

    return {
        "payment": locked_payment,
        "result": "success",
        "message": "Payment successfully verified.",
    }
