from django.urls import include, path, re_path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenBlacklistView

from .auth_throttling import (
    ThrottledUserViewSet,
    ThrottledTokenObtainPairView,
    ThrottledTokenRefreshView,
    ThrottledTokenVerifyView,
    ThrottledTokenBlacklistView,
)

router = DefaultRouter()
router.register("users", ThrottledUserViewSet)

urlpatterns = [
    path("", include(router.urls)),
    re_path(
        r"^jwt/create/?$",
        ThrottledTokenObtainPairView.as_view(),
        name="jwt-create",
    ),
    re_path(
        r"^jwt/refresh/?$",
        ThrottledTokenRefreshView.as_view(),
        name="jwt-refresh",
    ),
    re_path(
        r"^jwt/verify/?$",
        ThrottledTokenVerifyView.as_view(),
        name="jwt-verify",
    ),
    re_path(
        r"^jwt/logout/?$",
        TokenBlacklistView.as_view(),
        name="jwt-logout",
    ),
]



