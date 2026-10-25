from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status

from .services import (
    initiate_payment,
    process_callback,
    PaymentError,
    OrderNotFoundError,
    OrderAccessDeniedError,
    PaymentNotFoundError,
    PaymentVerificationError,
)


class StartPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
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

        callback_url = request.build_absolute_uri(
            "/payments/callback/"
        )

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

    def get(self, request):
        authority = request.query_params.get("Authority")
        gateway_status = request.query_params.get("Status")

        if not authority or not gateway_status:
            return Response(
                {"detail": "Authority and Status are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = process_callback(
                authority=authority,
                gateway_status=gateway_status,
            )

        except PaymentNotFoundError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_404_NOT_FOUND,
            )

        except PaymentVerificationError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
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
                "payment_status": payment.status,
                "result": result["result"],
                "message": result["message"],
                "ref_id": payment.ref_id,
            },
            status=status.HTTP_200_OK,
        )