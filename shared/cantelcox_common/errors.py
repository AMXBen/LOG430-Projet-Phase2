"""Format d'erreur JSON unifié (ADR-003)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]] = []
    trace_id: str
    timestamp: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class DomainError(Exception):
    """Erreur métier avec code HTTP et identifiant stable."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 422,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []


def get_trace_id(request: Request) -> str:
    return request.headers.get("X-Request-ID") or str(uuid4())


def error_response(
    code: str,
    message: str,
    status_code: int,
    trace_id: str,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=message,
            details=details or [],
            trace_id=trace_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    )
    return JSONResponse(status_code=status_code, content=body.model_dump())


def register_exception_handlers(app) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError):
        return error_response(
            exc.code,
            exc.message,
            exc.status_code,
            get_trace_id(request),
            exc.details,
        )

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        return error_response(
            "INTERNAL_ERROR",
            "Une erreur interne est survenue",
            500,
            get_trace_id(request),
        )
