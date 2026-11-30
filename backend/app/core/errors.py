"""The one error shape the API returns.

Every refusal carries a stable ``code``, one human sentence in ``message``, and
the offending ``field`` when the refusal is about one input. Personal data never
appears in any of them: messages are redacted before they leave this module
(BR8.3), and validation messages name the field rather than echoing its value
(BR7.5).
"""

import logging
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.redaction import redact

logger = logging.getLogger(__name__)


class AppError(Exception):
    """A refusal the caller can branch on."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        field: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        # A refusal that has to say *when* to retry cannot go through the body
        # alone: a browser reads `Retry-After` as a header, and the 429 contract
        # names it. Absent unless a refusal sets it.
        self.headers = headers


def unauthenticated(message: str = "Sign in to continue.") -> AppError:
    """401: no usable session on a workspace-scoped call (BR7.1)."""
    return AppError(401, "unauthenticated", message)


def forbidden(message: str, action: Optional[str] = None) -> AppError:
    """403: the session's role may not perform this action (BR7.2)."""
    return AppError(403, "forbidden", message, field=action)


def not_found(message: str = "Not found.") -> AppError:
    """404: the row is absent or belongs to another workspace (BR7.3)."""
    return AppError(404, "not_found", message)


def conflict(message: str) -> AppError:
    """409: the request collides with current state (BR1.8, BR7.8)."""
    return AppError(409, "conflict", message)


def database_unavailable(message: str = "The database is not available. Try again.") -> AppError:
    """503: the request was fine and the store could not serve it (BR8.1).

    Distinct from `500` on purpose: a `500` says this code is wrong, a `503` says try
    again, and a person deciding whether to retry needs the difference.
    """
    return AppError(503, "database_unavailable", message)


def too_large(message: str, field: Optional[str] = None) -> AppError:
    """413: the request is valid but its size is past a stated ceiling (NFR-SC1).

    A `413` is not a validation failure — nothing the caller typed is wrong — so it
    carries its own code and the field or dimension the ceiling applies to.
    """
    return AppError(413, "export_too_large", message, field=field)


def invalid_input(field: str, message: str, status_code: int = 422) -> AppError:
    """422/400: one input failed validation; the message names the field only."""
    return AppError(status_code, "invalid_input", message, field=field)


def error_payload(error: AppError) -> Dict[str, Any]:
    """Render an ``AppError`` as the response body, redacted."""
    body: Dict[str, Any] = {"code": error.code, "message": redact(error.message)}
    if error.field:
        body["field"] = error.field
    return {"detail": body}


def install_error_handlers(app: FastAPI) -> None:
    """Register the handlers that keep every failure in the same shape."""

    @app.exception_handler(AppError)
    async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("%s %s failed: %s", request.method, request.url.path, exc.code)
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # BR7.5: name the field, never echo the value that failed.
        errors = exc.errors()
        raw_location = list(errors[0].get("loc", ()) if errors else ())
        location = [
            part
            for part in raw_location
            if part not in ("body", "query", "path", "header", "cookie")
        ]
        field = ".".join(str(part) for part in location) or (raw_location[0] if raw_location else "body")
        return JSONResponse(
            status_code=422,
            content={
                "detail": {
                    "code": "invalid_input",
                    "message": f"{field} is missing or not valid.",
                    "field": field,
                }
            },
        )

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        # BR8.2: log with enough context to find it again, and surface a cause
        # rather than a stack trace. The exception text is redacted because an
        # exception message can quote the row that caused it.
        logger.exception("%s %s failed: %s", request.method, request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "detail": {
                    "code": "internal_error",
                    "message": redact(f"Something went wrong: {type(exc).__name__}"),
                }
            },
        )
