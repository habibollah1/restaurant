"""Convert unhandled API exceptions into safe production responses."""

from django.conf import settings

from config.errors import (
    GENERIC_SERVER_ERROR,
    is_api_request,
    json_error_response,
    log_unhandled_exception,
)


class APIExceptionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if not is_api_request(request):
            return None

        log_unhandled_exception(request, exception)

        # Development keeps Django's debug traceback page.
        if settings.DEBUG:
            return None

        return json_error_response(GENERIC_SERVER_ERROR, 500)
