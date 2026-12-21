"""Helpers for invalidating JWT refresh tokens after credential changes."""

from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)


def blacklist_refresh_tokens_for_user(user):
    """Blacklist every outstanding refresh token issued to ``user``.

    Access tokens remain valid until they expire. Refresh reuse after a
    password change or reset is rejected by the blacklist app.
    """
    if user is None or not getattr(user, "pk", None):
        return

    for outstanding in OutstandingToken.objects.filter(user_id=user.pk):
        BlacklistedToken.objects.get_or_create(token=outstanding)
