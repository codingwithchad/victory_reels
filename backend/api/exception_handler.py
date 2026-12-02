"""
Custom DRF exception handler.

Logs all API errors (4xx, 5xx) with structured context (path, method,
user, status code) and delegates response building to DRF's default handler.
"""

import logging

from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("api.errors")


def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)

    request = context.get("request")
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
