"""Shared OpenAPI helpers for menu endpoints (documentation only)."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, inline_serializer
from rest_framework import serializers

GUEST_CART_TOKEN_PARAMETER = OpenApiParameter(
    name="X-Cart-Token",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.HEADER,
    required=False,
    description=(
        "Guest cart token returned in `guest_token` when an anonymous cart "
        "is created. Required for guest access to retrieve that cart and "
        "manage its items. Not a global API authentication scheme; "
        "authenticated customers use JWT instead."
    ),
)

CART_PK_PATH_PARAMETER = OpenApiParameter(
    name="cart_pk",
    type=OpenApiTypes.UUID,
    location=OpenApiParameter.PATH,
    description="Cart UUID primary key.",
)

CART_ITEM_ID_PATH_PARAMETER = OpenApiParameter(
    name="id",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.PATH,
    description="Cart item integer primary key.",
)

FOOD_PK_PATH_PARAMETER = OpenApiParameter(
    name="food_pk",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.PATH,
    description="Food integer primary key.",
)

COMMENT_ID_PATH_PARAMETER = OpenApiParameter(
    name="id",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.PATH,
    description="Comment integer primary key.",
)

ORDER_PK_PATH_PARAMETER = OpenApiParameter(
    name="order_pk",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.PATH,
    description="Order integer primary key.",
)

ORDER_ITEM_ID_PATH_PARAMETER = OpenApiParameter(
    name="id",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.PATH,
    description="Order item integer primary key.",
)

CategoryConflictSerializer = inline_serializer(
    name="CategoryDeleteConflict",
    fields={
        "error": serializers.CharField(),
    },
)

OrderConflictSerializer = inline_serializer(
    name="OrderConflict",
    fields={
        "detail": serializers.CharField(),
    },
)
