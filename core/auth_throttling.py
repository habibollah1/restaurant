from django.conf import settings
from django.contrib.auth import get_user_model
from djoser import utils as djoser_utils
from djoser.views import UserViewSet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)

from .jwt_security import blacklist_refresh_tokens_for_user

ACCOUNT_RECOVERY_UNAVAILABLE = "Account recovery is temporarily unavailable."


class ThrottledUserViewSet(UserViewSet):
    """
    Apply dedicated limits to sensitive Djoser actions.
    Global anonymous/user limits still apply as well.
    """

    action_scopes = {
        "create": "register",
        "activation": "activation",
        "resend_activation": "activation",
        "reset_password": "password_reset",
        "reset_password_confirm": "password_reset",
        "set_password": "set_password",
        "reset_username": "username_reset",
        "reset_username_confirm": "username_reset",
    }

    def get_throttles(self):
        scope = self.action_scopes.get(getattr(self, "action", None))

        if scope:
            self.throttle_scope = scope

        throttles = super().get_throttles()

        if scope:
            throttles.append(ScopedRateThrottle())

        return throttles

    @staticmethod
    def _account_recovery_unavailable_response():
        return Response(
            {"detail": ACCOUNT_RECOVERY_UNAVAILABLE},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    @action(["post"], detail=False)
    def reset_password(self, request, *args, **kwargs):
        if not settings.EMAIL_ENABLED:
            return self._account_recovery_unavailable_response()
        return super().reset_password(request, *args, **kwargs)

    @action(["post"], detail=False, url_path="reset_username")
    def reset_username(self, request, *args, **kwargs):
        if not settings.EMAIL_ENABLED:
            return self._account_recovery_unavailable_response()
        return super().reset_username(request, *args, **kwargs)

    @action(["post"], detail=False)
    def set_password(self, request, *args, **kwargs):
        response = super().set_password(request, *args, **kwargs)
        if response.status_code < 400:
            blacklist_refresh_tokens_for_user(request.user)
        return response

    @action(["post"], detail=False)
    def reset_password_confirm(self, request, *args, **kwargs):
        response = super().reset_password_confirm(request, *args, **kwargs)
        if response.status_code < 400:
            user = self._user_from_reset_uid(request.data.get("uid"))
            blacklist_refresh_tokens_for_user(user)
        return response

    @staticmethod
    def _user_from_reset_uid(uid):
        if not uid:
            return None
        try:
            user_id = djoser_utils.decode_uid(uid)
            return get_user_model().objects.filter(pk=user_id).first()
        except (TypeError, ValueError, OverflowError):
            return None


class ScopedJWTThrottleMixin:
    def get_throttles(self):
        throttles = super().get_throttles()
        throttles.append(ScopedRateThrottle())
        return throttles


class ThrottledTokenObtainPairView(ScopedJWTThrottleMixin, TokenObtainPairView):
    throttle_scope = "login"


class ThrottledTokenRefreshView(ScopedJWTThrottleMixin, TokenRefreshView,):
    throttle_scope = "token_refresh"


class ThrottledTokenVerifyView(ScopedJWTThrottleMixin, TokenVerifyView):
    throttle_scope = "token_verify"


class ThrottledTokenBlacklistView(ScopedJWTThrottleMixin, TokenBlacklistView):
    throttle_scope = "token_blacklist"
