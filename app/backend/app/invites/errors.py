"""Error helpers for invites/OTP/reset. The ApiError class and handlers live in app.core.errors (Abdul Rehman Javaid)."""
from __future__ import annotations

from app.core.errors import ApiError

__all__ = ["ApiError", "invalid_link", "validation"]


def invalid_link() -> ApiError:
    return ApiError(410, "invalid_link", "This link has expired or was already used.")


def validation(fields: dict[str, str]) -> ApiError:
    return ApiError(422, "validation_error", "Please check the highlighted fields.", fields=fields)
