from django.conf import settings
from django.http import HttpResponseRedirect
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status

from .serializers import (
    PaymentDetailErrorSerializer,
    PaymentStatusQuerySerializer,
    PaymentStatusResponseSerializer,
    StartPaymentRequestSerializer,
    StartPaymentResponseSerializer,
)
from .services import (
    get_order_payment_status,
    initiate_payment,
    process_callback,
    PaymentError,
    OnlinePaymentDisabledError,
    OrderNotFoundError,
    OrderAccessDeniedError,
    PaymentFinalizationError,
    PaymentNotFoundError,
    PaymentVerificationError,
)
from .url_utils import (
    build_frontend_payment_redirect_url,
    build_zarinpal_callback_url,
)

ONLINE_PAYMENT_UNAVAILABLE = "Online payment is temporarily unavailable."


def _payment_result_redirect(*, outcome, order_id=None, notice=None):
    """
    302 Found: callback is a browser GET from the gateway; redirect the
    same navigation to a fixed frontend result page for display/polling.
    """
    return HttpResponseRedirect(
        build_frontend_payment_redirect_url(
            outcome=outcome,
            order_id=order_id,
            notice=notice,
        )
    )


class StartPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["payments"],
        summary="Start Zarinpal payment for an order",
        description=(
            "Creates or resumes a payment session for the given order owned by "
            "the authenticated user and returns the gateway redirect URL. "
            "Requires `Authorization: JWT <access-token>`."
        ),
        request=StartPaymentRequestSerializer,
        responses={
            200: StartPaymentResponseSerializer,
            400: OpenApiResponse(
                response=PaymentDetailErrorSerializer,
                description="Missing/invalid order_id or payment business error.",
            ),
            403: OpenApiResponse(
                response=PaymentDetailErrorSerializer,
                description="Authenticated user does not own the order.",
            ),
            404: OpenApiResponse(
                response=PaymentDetailErrorSerializer,
                description="Order not found.",
            ),
            503: OpenApiResponse(
                response=PaymentDetailErrorSerializer,
                description="Online payment is temporarily unavailable.",
            ),
        },
    )
    def post(self, request):
        if not settings.ONLINE_PAYMENT_ENABLED:
            return Response(
                {"detail": ONLINE_PAYMENT_UNAVAILABLE},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        order_id = request.data.get("order_id")

        if order_id is None:
            return Response(
                {"detail": "order_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            order_id = int(order_id)
        except (TypeError, ValueError):
            return Response(
                {"detail": "Invalid order_id."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        callback_url = build_zarinpal_callback_url()

        try:
            result = initiate_payment(
                order_id=order_id,
                user=request.user,
                callback_url=callback_url,
            )

        except OrderNotFoundError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_404_NOT_FOUND,
            )

        except OrderAccessDeniedError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_403_FORBIDDEN,
            )

        except OnlinePaymentDisabledError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        except PaymentError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment = result["payment"]

        return Response(
            {
                "payment_id": payment.id,
                "order_id": payment.order_id,
                "amount": str(payment.amount),
                "status": payment.status,
                "payment_url": result["payment_url"],
            },
            status=status.HTTP_200_OK,
        )


class PaymentCallbackView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["payments"],
        summary="Zarinpal payment callback",
        description=(
            "Public gateway callback. Zarinpal redirects the browser here with "
            "`Authority` and `Status`. The backend verifies the payment with the "
            "gateway, updates Payment/Order when the outcome is definitive, then "
            "HTTP-redirects the browser to a fixed frontend result page under "
            "`FRONTEND_BASE_URL`. Query hints are not authoritative; the SPA must "
            "call `GET /payments/status/` for the trusted result."
        ),
        auth=[],
        parameters=[
            OpenApiParameter(
                name="Authority",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Payment authority returned by Zarinpal.",
            ),
            OpenApiParameter(
                name="Status",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Gateway status string (for example OK or NOK).",
            ),
        ],
        responses={
            302: OpenApiResponse(
                description=(
                    "Browser redirect to `/payment/success`, `/payment/failed`, "
                    "or `/payment/pending` on the configured frontend origin."
                ),
            ),
        },
    )
    def get(self, request):
        authority = request.query_params.get("Authority")
        gateway_status = request.query_params.get("Status")

        if not authority or not gateway_status:
            return _payment_result_redirect(outcome="failed")

        if not settings.ONLINE_PAYMENT_ENABLED:
            return _payment_result_redirect(outcome="failed")

        try:
            result = process_callback(
                authority=authority,
                gateway_status=gateway_status,
            )

        except PaymentNotFoundError:
            return _payment_result_redirect(outcome="failed")

        except OnlinePaymentDisabledError:
            return _payment_result_redirect(outcome="failed")

        except PaymentFinalizationError as exc:
            order_id = getattr(getattr(exc, "payment", None), "order_id", None)
            return _payment_result_redirect(
                outcome="pending",
                order_id=order_id,
                notice="finalization_pending",
            )

        except PaymentVerificationError as exc:
            order_id = getattr(getattr(exc, "payment", None), "order_id", None)
            return _payment_result_redirect(
                outcome="pending",
                order_id=order_id,
            )

        except PaymentError:
            return _payment_result_redirect(outcome="failed")

        payment = result["payment"]
        outcome = result["result"]

        if outcome == "success":
            return _payment_result_redirect(
                outcome="success",
                order_id=payment.order_id,
            )

        if outcome in {"failed", "canceled", "duplicate"}:
            return _payment_result_redirect(
                outcome="failed",
                order_id=payment.order_id,
            )

        # Defensive fallback for unexpected result labels.
        return _payment_result_redirect(
            outcome="pending",
            order_id=payment.order_id,
        )


class PaymentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["payments"],
        summary="Payment status for an owned order",
        description=(
            "Returns a safe payment-status snapshot for an order owned by the "
            "authenticated user. Prefer a successful payment over a newer "
            "pending/failed payment. `duplicate_review` is true when another "
            "gateway-confirmed payment still needs manual review. Does not "
            "expose Authority or raw gateway payloads."
        ),
        parameters=[
            OpenApiParameter(
                name="order_id",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=True,
            ),
        ],
        responses={
            200: PaymentStatusResponseSerializer,
            400: OpenApiResponse(
                response=PaymentDetailErrorSerializer,
                description="Missing or invalid order_id.",
            ),
            401: OpenApiResponse(description="Authentication required."),
            404: OpenApiResponse(
                response=PaymentDetailErrorSerializer,
                description="Order not found for this user.",
            ),
        },
    )
    def get(self, request):
        query = PaymentStatusQuerySerializer(data=request.query_params)
        if not query.is_valid():
            return Response(
                {"detail": "order_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payload = get_order_payment_status(
                order_id=query.validated_data["order_id"],
                user=request.user,
            )
        except OrderNotFoundError:
            return Response(
                {"detail": "Order does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            PaymentStatusResponseSerializer(payload).data,
            status=status.HTTP_200_OK,
        )
