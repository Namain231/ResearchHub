import logging

from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import exception_handler

from services.errors import LLMError, ResearchHubError

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    if isinstance(exc, LLMError):
        return Response({"detail": str(exc)}, status=503)
    if isinstance(exc, ResearchHubError):
        body = {"detail": str(exc)}
        errors = getattr(exc, "errors", None)
        if errors:
            body["errors"] = errors
        return Response(body, status=400)

    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API error")
        detail = "An unexpected error occurred."
        if settings.DEBUG:
            detail = f"{exc.__class__.__name__}: {exc}"
        return Response({"detail": detail}, status=500)
    data = response.data
    if isinstance(data, list):
        response.data = {"detail": "Request validation failed.", "errors": {"non_field_errors": data}}
    elif isinstance(data, dict) and "detail" not in data:
        response.data = {"detail": "Request validation failed.", "errors": data}
    return response
