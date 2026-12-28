
from datetime import timedelta

from django.conf import settings
from django.db import OperationalError, transaction
from django.utils import timezone

from menu.models import Order
from menu.order_status import (
    OrderStatusTransitionError,
    mark_order_paid,
)
from .models import Payment
from .gateways.zarinpal import (
    ZarinpalGateway,
    ZarinpalError,
    ZarinpalTimeoutError,
    ZarinpalConnectionError,
)


class PaymentError(Exception):
    pass


class OnlinePaymentDisabledError(PaymentError):
    """Raised when online payment is disabled before any gateway call."""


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
    def __init__(self, message, *, payment=None):
        super().__init__(message)
        self.payment = payment


class PaymentFinalizationError(PaymentVerificationError):
    """Verify succeeded, but saving that result did not commit."""


def _is_mysql_deadlock(exc):
    return bool(exc.args) and exc.args[0] == 1213


def _commit_db_attempt(operation, *, payment, finalization=False):
    """Retry only the database transaction after MySQL error 1213.

    The callable must open its own atomic block. Gateway verification
    stays outside this loop so a saved result is never requested again.
    ``finalization=True`` is only for a verify result that already
    succeeded and could not be committed.
    """
    last_error = None
    for _attempt in range(3):
        try:
            return operation()
        except OperationalError as exc:
            if not _is_mysql_deadlock(exc):
                raise
            last_error = exc
    error_class = (
        PaymentFinalizationError
        if finalization
        else PaymentVerificationError
    )
    raise error_class(
        "Saving the payment result hit a database deadlock.",
        payment=payment,
    ) from last_error


def _mark_payment_unsuccessful(payment, *, status, message):
    def attempt():
        with transaction.atomic():
            # Lock the order before the payment, matching settlement.
            # The order row is not updated on this path.
            Order.objects.select_for_update().get(pk=payment.order_id)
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

    return _commit_db_attempt(attempt, payment=payment)


def _finalize_successful_verification(payment, *, ref_id):
    if ref_id is None:
        raise PaymentVerificationError(
            "Gateway verification succeeded without a reference ID."
        )

    def attempt():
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

            locked_payment.ref_id = str(ref_id)
            locked_payment.verified_at = timezone.now()

            def mark_duplicate():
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

            # Under select_for_update, order status cannot change until we
            # commit/rollback. Non-UNPAID (including CANCELED) must not become
            # a normal SUCCESS settlement.
            if (
                another_success_exists
                or locked_order.status != Order.STATUS_ORDER_UNPAID
            ):
                return mark_duplicate()

            try:
                mark_order_paid(locked_order)
            except OrderStatusTransitionError:
                return mark_duplicate()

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

            return {
                "payment": locked_payment,
                "result": "success",
                "message": "Payment successfully verified.",
            }

    return _commit_db_attempt(
        attempt,
        payment=payment,
        finalization=True,
    )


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


def _require_online_payment_enabled():
    if not settings.ONLINE_PAYMENT_ENABLED:
        raise OnlinePaymentDisabledError(
            "Online payment is temporarily unavailable."
        )


def _verify_with_gateway(payment, authority):
    _require_online_payment_enabled()
    gateway = ZarinpalGateway()

    try:
        return gateway.verify_payment(
            amount_toman=payment.amount,
            authority=authority,
        )
    except (ZarinpalTimeoutError, ZarinpalConnectionError) as exc:
        raise PaymentVerificationError(
            "Payment verification outcome is unknown. "
            "Do not treat this payment as failed yet.",
            payment=payment,
        ) from exc
    except ZarinpalError as exc:
        raise PaymentVerificationError(str(exc), payment=payment) from exc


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
    _require_online_payment_enabled()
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
    _require_online_payment_enabled()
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


def _authorityless_pending_is_claimable(locked_payment, *, now):
    """
    True when a PENDING row with no Authority may be claimed for retry.

    A non-empty failure_message means the previous request finished without
    an Authority. An empty failure_message usually means a request may still
    be in flight; after PAYMENT_INIT_STALE_SECONDS the row is treated as an
    abandoned crash and becomes claimable.
    """
    if (
        locked_payment.status != Payment.Status.PENDING
        or locked_payment.authority
    ):
        return False

    if locked_payment.failure_message:
        return True

    stale_after = timedelta(seconds=settings.PAYMENT_INIT_STALE_SECONDS)
    return locked_payment.created_at <= (now - stale_after)


def _claim_authorityless_retry(payment):
    """
    Claim a PENDING payment that has no Authority so another gateway request
    can run. Returns False when a concurrent in-flight attempt still owns it.
    """
    now = timezone.now()
    with transaction.atomic():
        locked_payment = Payment.objects.select_for_update().get(
            pk=payment.pk
        )
        if not _authorityless_pending_is_claimable(locked_payment, now=now):
            return False

        locked_payment.failure_message = ""
        locked_payment.save(update_fields=["failure_message"])
        return True


def fail_authorityless_pending_payments(order_id, *, reason, force=False):
    """
    Mark PENDING payments that never received an Authority as failed.

    Safe under the caller's order row lock: no customer charge exists yet.
    When ``force`` is False, only rows with a recorded failure or older than
    PAYMENT_INIT_STALE_SECONDS are failed. Returns the number of rows updated.
    """
    now = timezone.now()
    stale_after = timedelta(seconds=settings.PAYMENT_INIT_STALE_SECONDS)
    updated = 0
    pending = (
        Payment.objects
        .select_for_update()
        .filter(
            order_id=order_id,
            status=Payment.Status.PENDING,
            authority__isnull=True,
        )
        .order_by("pk")
    )
    for payment in pending:
        claimable = force or payment.failure_message or (
            payment.created_at <= (now - stale_after)
        )
        if not claimable:
            continue
        payment.status = Payment.Status.FAILED
        payment.failure_message = payment.failure_message or reason
        payment.save(update_fields=["status", "failure_message"])
        updated += 1
    return updated


def resolve_stale_pending_for_expiry(order_id):
    """
    Prepare an aged unpaid order for cancellation by settling pending payments.

    Authority-less PENDING rows are failed immediately. PENDING rows that have
    an Authority are verified with the gateway: successful payments settle the
    order, definitive failures are marked failed, and unknown outcomes leave
    the row pending so expiry skips the order.

    Returns:
        "paid" when the order was settled by gateway verification
        "ready" when no blocking pending payment remains
        "blocked" when a pending Authority outcome is still unknown
    """
    with transaction.atomic():
        try:
            order = (
                Order.objects
                .select_for_update()
                .get(pk=order_id)
            )
        except Order.DoesNotExist:
            return "ready"

        if order.status == Order.STATUS_ORDER_PAID:
            return "paid"
        if order.status != Order.STATUS_ORDER_UNPAID:
            return "ready"

        # Disabled payment must not verify, settle, fail, or cancel an
        # Authority that may already represent a real gateway session.
        if not settings.ONLINE_PAYMENT_ENABLED:
            pending_authority_exists = (
                Payment.objects
                .filter(
                    order_id=order.pk,
                    status=Payment.Status.PENDING,
                )
                .exclude(authority__isnull=True)
                .exclude(authority="")
                .exists()
            )
            if pending_authority_exists:
                return "blocked"

        fail_authorityless_pending_payments(
            order.pk,
            reason="Expired before gateway authority was issued.",
            force=True,
        )

        pending = list(
            Payment.objects
            .select_for_update()
            .filter(order_id=order.pk, status=Payment.Status.PENDING)
            .exclude(authority__isnull=True)
            .exclude(authority="")
            .order_by("pk")
        )

    for payment in pending:
        try:
            verification = _verify_with_gateway(payment, payment.authority)
        except PaymentVerificationError:
            return "blocked"

        code = verification.get("code")
        if code in (100, 101):
            _finalize_successful_verification(
                payment,
                ref_id=verification.get("ref_id"),
            )
            return "paid"

        message = verification.get("message") or (
            f"Gateway verification failed. Code: {code}"
        )
        _mark_payment_unsuccessful(
            payment,
            status=Payment.Status.FAILED,
            message=message,
        )

    return "ready"


def initiate_payment(order_id, user, callback_url):
    _require_online_payment_enabled()
    payment, created = start_payment(order_id, user)

    if not created:
        if not payment.authority:
            if not _claim_authorityless_retry(payment):
                raise PaymentInitializationInProgressError(
                    "Payment initialization is already in progress."
                )
            return _request_authority_for_payment(payment, callback_url)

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
    _require_online_payment_enabled()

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

    # Query Status is a browser hint only. Anyone who knows Authority can
    # replay the callback, so Payment/Order state changes only after
    # Zarinpal verify using the amount stored on the Payment row.
    # A late confirmation after a local failed/canceled row is recovered
    # when verify returns 100/101.
    if payment.status not in (
        Payment.Status.PENDING,
        Payment.Status.FAILED,
        Payment.Status.CANCELED,
    ):
        raise PaymentVerificationError(
            "This payment is no longer pending.",
            payment=payment,
        )

    verification = _verify_with_gateway(payment, authority)
    return _apply_verification_result(
        payment,
        verification,
        gateway_status,
    )


def get_order_payment_status(*, order_id, user):
    """
    Return a safe payment-status snapshot for the authenticated order owner.

    Prefers a successful payment over a newer pending/failed row so the UI
    does not hide a settled payment behind a later retry attempt.
    """
    try:
        order_id = int(order_id)
    except (TypeError, ValueError):
        raise OrderNotFoundError("Order does not exist.")

    order = (
        Order.objects
        .filter(pk=order_id, customer__user_id=user.id)
        .first()
    )
    if order is None:
        # Same response for missing and foreign orders (anti-enumeration).
        raise OrderNotFoundError("Order does not exist.")

    success_payment = (
        Payment.objects
        .filter(order=order, status=Payment.Status.SUCCESS)
        .order_by("-verified_at", "-created_at", "-pk")
        .first()
    )
    payment = success_payment or (
        Payment.objects
        .filter(order=order)
        .order_by("-created_at", "-pk")
        .first()
    )

    duplicate_review = Payment.objects.filter(
        order=order,
        status=Payment.Status.DUPLICATE,
    ).exists()

    if payment is None:
        return {
            "order_id": order.id,
            "order_status": order.status,
            "payment_status": "none",
            "payment_id": None,
            "amount": None,
            "duplicate_review": False,
        }

    return {
        "order_id": order.id,
        "order_status": order.status,
        "payment_status": payment.status,
        "payment_id": payment.id,
        "amount": str(payment.amount),
        "duplicate_review": duplicate_review,
    }
