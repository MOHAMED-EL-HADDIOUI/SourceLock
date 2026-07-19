"""Structured error handling."""

from src.errors.handlers import register_error_handlers
from src.errors.models import ErrorResponse

__all__ = ["register_error_handlers", "ErrorResponse"]
