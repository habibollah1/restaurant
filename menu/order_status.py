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


@transaction.atomic
def cancel_order(order_id):
    """
    Cancel an unpaid order under a row lock.

    Idempotent when the order is already canceled. Raises
    ``OrderNotCancelableError`` when the order is paid (or otherwise not
    cancelable). Does not mutate Payment rows.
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
