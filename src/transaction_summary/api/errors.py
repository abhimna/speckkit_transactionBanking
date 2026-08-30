"""Error envelope, identical in shape for every rejection this API can produce (FR-015)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from transaction_summary.domain.violations import Violation
from transaction_summary.observability.logging import get_correlation_id


class ValidationViolationModel(BaseModel):
    index: int | None
    field: str
    code: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    correlation_id: str
    details: list[ValidationViolationModel] = []


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class ValidationFailedError(Exception):
    def __init__(self, violations: list[Violation]) -> None:
        self.violations = violations


class TransactionLimitExceededError(Exception):
    def __init__(self, limit: int, submitted: int) -> None:
        self.limit = limit
        self.submitted = submitted


def _envelope(code: str, message: str, violations: list[Violation] | None = None) -> dict[str, Any]:
    return ErrorEnvelope(
        error=ErrorBody(
            code=code,
            message=message,
            correlation_id=get_correlation_id(),
            details=[
                ValidationViolationModel(index=v.index, field=v.field, code=v.code, message=v.message)
                for v in (violations or [])
            ],
        )
    ).model_dump()


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ValidationFailedError)
    async def handle_validation_failed(request: Request, exc: ValidationFailedError) -> JSONResponse:
        message = (
            f"The request contains {len(exc.violations)} invalid value(s). All problems found "
            "are listed below; correcting every one of them will let the request through."
        )
        return JSONResponse(status_code=422, content=_envelope("validation_failed", message, exc.violations))

    @app.exception_handler(TransactionLimitExceededError)
    async def handle_limit_exceeded(request: Request, exc: TransactionLimitExceededError) -> JSONResponse:
        message = (
            f"Request contains {exc.submitted} transactions, exceeding the documented maximum "
            f"of {exc.limit}."
        )
        return JSONResponse(status_code=413, content=_envelope("transaction_limit_exceeded", message))

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "unauthorized" if exc.status_code == 401 else "http_error"
        return JSONResponse(status_code=exc.status_code, content=_envelope(code, str(exc.detail)))

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        violations = []
        for err in exc.errors():
            loc = err.get("loc", ())
            field_name = str(loc[-1]) if loc else "body"
            violations.append(
                Violation(
                    index=None,
                    field=field_name,
                    code="body_malformed",
                    message=err.get("msg", "Malformed request body."),
                )
            )
        return JSONResponse(
            status_code=422,
            content=_envelope("validation_failed", "The request body is malformed.", violations),
        )
