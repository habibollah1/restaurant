"""
Central order status transitions.

All writers that change Order.status (customer cancel, admin cancel, and
successful payment settlement) must go through this module so transitions
stay consistent under row locks.
"""

from django.db import transaction

from .models import Order


class OrderStatusError(Exception):
    """Base error for order status transitions."""


class OrderNotCancelableError(OrderStatusError):
    """Raised when an order cannot be canceled (e.g. already paid)."""


class OrderStatusTransitionError(OrderStatusError):
    """Raised when a requested status transition is not allowed."""


_ALLOWED_TRANSITIONS = frozenset({
    (Order.STATUS_ORDER_UNPAID, Order.STATUS_ORDER_CANCELED),
    (Order.STATUS_ORDER_UNPAID, Order.STATUS_ORDER_PAID),
})


def _apply_transition(locked_order, new_status):
    """
    Apply a status change on an order row already locked with select_for_update.

    No-op when the order is already in ``new_status``.
    """
    current = locked_order.status
    if current == new_status:
        return locked_order, False

    if (current, new_status) not in _ALLOWED_TRANSITIONS:
        raise OrderStatusTransitionError(
            f"Transition from {current!r} to {new_status!r} is not allowed."
        )

    locked_order.status = new_status
    locked_order.save(update_fields=["status"])
    return locked_order, True


def _lock_order_payments(order_id):
    """Lock payment rows for an order after the order row is already locked."""
    from payments.models import Payment

    return list(
        Payment.objects
        .select_for_update()
        .filter(order_id=order_id)
        .order_by("pk")
    )


@transaction.atomic
def cancel_order(order_id):
    """
    Cancel an unpaid order under a row lock.

    Idempotent when the order is already canceled. Raises
    ``OrderNotCancelableError`` when the order is paid, otherwise not
    cancelable, or when a successful or still-pending payment exists.
    Pending payments are left unchanged: their outcome is unknown until
    gateway verification.
    """
    locked_order = (
        Order.objects
        .select_for_update()
        .get(pk=order_id)
    )

    if locked_order.status == Order.STATUS_ORDER_CANCELED:
        return locked_order

    if locked_order.status == Order.STATUS_ORDER_PAID:
        raise OrderNotCancelableError("Paid orders cannot be canceled.")

    if locked_order.status != Order.STATUS_ORDER_UNPAID:
        raise OrderNotCancelableError(
            "Only unpaid orders can be canceled."
        )

    from payments.models import Payment
    from payments.services import fail_authorityless_pending_payments

    # Crash mid start-payment can leave PENDING rows with no Authority.
    # Those never reached a payable gateway session and may be abandoned.
    fail_authorityless_pending_payments(
        locked_order.pk,
        reason="Abandoned before gateway authority was issued.",
        force=True,
    )

    payments = _lock_order_payments(locked_order.pk)

    if any(payment.status == Payment.Status.SUCCESS for payment in payments):
        raise OrderNotCancelableError(
            "Orders with a successful payment cannot be canceled."
        )

    if any(payment.status == Payment.Status.PENDING for payment in payments):
        raise OrderNotCancelableError(
            "Orders with a payment in progress cannot be canceled."
        )

    order, _changed = _apply_transition(
        locked_order,
        Order.STATUS_ORDER_CANCELED,
    )
    return order


def mark_order_paid(locked_order):
    """
    Transition a locked unpaid order to paid.

    Caller must already hold ``select_for_update`` on the order inside an
    atomic block (typically payment finalization).
    """
    order, _changed = _apply_transition(
        locked_order,
        Order.STATUS_ORDER_PAID,
    )
    return order


def settle_free_order(order):
    """
    Mark a zero-amount unpaid order as paid without contacting a gateway.

    Caller must already be inside a transaction. The order row is locked
    before the paid transition so coupon consumption stays atomic with
    checkout.
    """
    locked_order = (
        Order.objects
        .select_for_update()
        .get(pk=order.pk)
    )

    if locked_order.total_price > 0:
        raise OrderStatusTransitionError(
            "Only zero-amount orders can be settled without payment."
        )

    if locked_order.status == Order.STATUS_ORDER_PAID:
        return locked_order

    if locked_order.status != Order.STATUS_ORDER_UNPAID:
        raise OrderStatusTransitionError(
            "Only unpaid zero-amount orders can be settled without payment."
        )

    return mark_order_paid(locked_order)
