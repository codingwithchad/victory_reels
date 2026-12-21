"""
Custom DRF exception handler.

Logs all API errors (4xx, 5xx) with structured context (path, method,
user, status code) and delegates response building to DRF's default handler.
"""

import logging
import uuid

from django.conf import settings
from rest_framework.response import Response

from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("api.errors")


def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)

    request = context.get("request")
    if response is None and not settings.DEBUG:
        # Not an API error but a bug (anything DRF doesn't know). Log it with
        # a short id and send that id back as JSON, so a tester can quote it
        # and the traceback can be found in the log. In DEBUG, Django's own
        # error page and the test client's re-raise are more useful.
        error_id = uuid.uuid4().hex[:8]
        user = getattr(request, "user", None)
        logger.error(
            "Unhandled error %s: %s %s", error_id,
            getattr(request, "method", "?"), getattr(request, "path", "?"),
            extra={
                "error_id": error_id,
                "user": str(user) if user and user.is_authenticated else "anonymous",
                "exc_type": type(exc).__name__,
            },
            exc_info=exc,
        )
        return Response(
            {"detail": "Something went wrong on our side.", "error_id": error_id},
            status=500,
        )

    if response is not None and request is not None:
        status_code = response.status_code
        user = getattr(request, "user", None)
        username = str(user) if user and user.is_authenticated else "anonymous"

        log_data = {
            "status": status_code,
            "method": request.method,
            "path": request.path,
            "user": username,
            "exc_type": type(exc).__name__,
        }

        if status_code >= 500:
            logger.error("API 5xx error", extra=log_data, exc_info=exc)
        else:
            logger.warning("API 4xx error", extra=log_data)

    return response
