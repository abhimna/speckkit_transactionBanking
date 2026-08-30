"""FastAPI application factory: middleware, auth configuration, exception handlers, routes."""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from transaction_summary.api import dependencies as auth_deps
from transaction_summary.api.errors import register_exception_handlers
from transaction_summary.api.routes import router
from transaction_summary.config import get_settings
from transaction_summary.observability.logging import (
    configure_logging,
    get_logger,
    set_correlation_id,
)

logger = get_logger(__name__)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        correlation_id = request.headers.get("X-Correlation-Id") or str(uuid.uuid4())
        set_correlation_id(correlation_id)
        logger.info("request_received", method=request.method, path=request.url.path)
        response = await call_next(request)
        response.headers["X-Correlation-Id"] = correlation_id
        return response


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    auth_deps.configure_verifier(settings.auth_verifier)

    app = FastAPI(title="Transaction Summary API", version="1.0.0")
    app.add_middleware(CorrelationIdMiddleware)
    register_exception_handlers(app)
    app.include_router(router)
    app.state.settings = settings
    return app
