"""Structured JSON logging with correlation-ID binding and mandatory redaction.

Redaction happens in the processor chain, not at call sites, so omitting sensitive fields is
the default rather than something every developer must remember (FR-030, research R10).
"""

from __future__ import annotations

import contextvars
import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

_correlation_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default=""
)

_REDACTED_KEYS = {
    "description",
    "amount",
    "transactions",
    "transaction",
    "customer_id",
    "authorization",
    "token",
    "raw_body",
}


def set_correlation_id(correlation_id: str) -> None:
    _correlation_id_var.set(correlation_id)


def get_correlation_id() -> str:
    return _correlation_id_var.get()


def _add_correlation_id(
    logger: Any, method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    event_dict["correlation_id"] = get_correlation_id()
    return event_dict


def _redact_sensitive(
    logger: Any, method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    for key in list(event_dict.keys()):
        if key.lower() in _REDACTED_KEYS:
            event_dict[key] = "[redacted]"
    return event_dict


class _DynamicStderrLogger:
    """Looks up `sys.stderr` at write time rather than binding a reference at configure time,
    so test harnesses that swap `sys.stderr` per-test (e.g. pytest's `capsys`) still see output."""

    def _write(self, message: str) -> None:
        print(message, file=sys.stderr)

    debug = info = warning = error = critical = exception = msg = _write


def _dynamic_stderr_logger_factory(*args: object) -> _DynamicStderrLogger:
    return _DynamicStderrLogger()


def configure_logging(log_level: str = "INFO") -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _add_correlation_id,
            _redact_sensitive,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(log_level.upper())),
        context_class=dict,
        logger_factory=_dynamic_stderr_logger_factory,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> Any:
    return structlog.get_logger(name)
