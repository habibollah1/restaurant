"""API error helpers that keep production responses generic."""

import logging

from django.conf import settings
from django.http import JsonResponse
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("config.errors")

GENERIC_SERVER_ERROR = "A server error occurred."
GENERIC_NOT_FOUND = "Not found."

_HTML_PREFIXES = (
    "/admin/",
    "/__debug__/",
    "/api/docs/",
)


def is_api_request(request):
    path = getattr(request, "path", "") or ""
    return not path.startswith(_HTML_PREFIXES)


def api_exception_handler(exc, context):
    """
    Keep DRF's JSON error contract for predicted API failures.

    Unexpected exceptions are left unhandled so they can be logged and
    converted into a generic 500 response.
    """
    return drf_exception_handler(exc, context)


def log_unhandled_exception(request, exception):
    logger.exception(
        "Unhandled exception method=%s path=%s",
        getattr(request, "method", "-"),
        getattr(request, "path", "-"),
    )


def json_error_response(detail, status_code):
    return JsonResponse({"detail": detail}, status=status_code)


def handler404(request, exception):
    if settings.DEBUG or not is_api_request(request):
        from django.views.defaults import page_not_found

        return page_not_found(request, exception)

    return json_error_response(GENERIC_NOT_FOUND, 404)


def handler500(request):
    if settings.DEBUG or not is_api_request(request):
        from django.views.defaults import server_error

        return server_error(request)

    return json_error_response(GENERIC_SERVER_ERROR, 500)
