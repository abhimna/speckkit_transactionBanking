"""Plain violation record — domain-owned, so `domain` never needs to import `api` or `schemas`
to describe what went wrong (see the import-linter contract in pyproject.toml)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Violation:
    index: int | None
    field: str
    code: str
    message: str
