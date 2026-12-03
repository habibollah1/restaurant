"""Helpers for building payment callback and frontend redirect URLs."""

from urllib.parse import urlencode, urljoin

from django.conf import settings
from django.urls import reverse


FRONTEND_PAYMENT_PATHS = {
    "success": "/payment/success",
    "failed": "/payment/failed",
    "pending": "/payment/pending",
}

# Informational redirect hints. They never decide payment success.
FRONTEND_PAYMENT_NOTICES = frozenset({
    "finalization_pending",
})


def build_zarinpal_callback_url():
    """
    Absolute callback URL registered with Zarinpal.

    Uses PUBLIC_BACKEND_URL + reversed callback path so the gateway is not
    tied to the Host header of the start-payment request.
    """
    path = reverse("payment-callback")
    base = settings.PUBLIC_BACKEND_URL.rstrip("/") + "/"
    return urljoin(base, path.lstrip("/"))


def build_frontend_payment_redirect_url(
    *,
    outcome,
    order_id=None,
    notice=None,
):
    """
    Build a fixed frontend result URL under FRONTEND_BASE_URL.

    ``outcome`` must be one of success|failed|pending. Optional ``order_id``
    and a non-authoritative ``result`` hint are included. ``notice`` is an
    optional informational code from FRONTEND_PAYMENT_NOTICES.
    """
    if outcome not in FRONTEND_PAYMENT_PATHS:
        raise ValueError(f"Unsupported payment redirect outcome: {outcome!r}")
    if notice is not None and notice not in FRONTEND_PAYMENT_NOTICES:
        raise ValueError(f"Unsupported payment redirect notice: {notice!r}")

    path = FRONTEND_PAYMENT_PATHS[outcome]
    base = settings.FRONTEND_BASE_URL.rstrip("/") + "/"
    target = urljoin(base, path.lstrip("/"))

    query = {"result": outcome}
    if order_id is not None:
        query["order_id"] = str(order_id)
    if notice is not None:
        query["notice"] = notice

    return f"{target}?{urlencode(query)}"
