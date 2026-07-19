"""Global exception handlers for FastAPI."""

import logging
import uuid

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from src.errors.models import ErrorDetail

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI):
    """Register global exception handlers on the FastAPI app."""

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": ErrorDetail(
                    code=f"HTTP_{exc.status_code}",
                    message=str(exc.detail),
                    request_id=request_id,
                ).model_dump()
            },
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        logger.warning("Validation error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": ErrorDetail(
                    code="VALIDATION_ERROR",
                    message=str(exc),
                    request_id=request_id,
                ).model_dump()
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": ErrorDetail(
                    code="INTERNAL_ERROR",
                    message="An internal error occurred",
                    details=str(exc) if logger.isEnabledFor(logging.DEBUG) else None,
                    request_id=request_id,
                ).model_dump()
            },
        )
