from djoser.views import UserViewSet
from rest_framework.throttling import ScopedRateThrottle

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)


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
