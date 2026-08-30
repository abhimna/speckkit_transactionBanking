"""Permissive boundary model — shape only, no business rules (research R3).

`transactions` is intentionally untyped `Any`: JSON naturally parses to a list of plain dicts,
and every business rule (is it a list, does each item have the right fields, are the values
valid) belongs to the domain rule registry (domain/rules.py), not to this boundary layer.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class RawSummaryRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    month: Any = None
    currency: Any = None
    transactions: Any = None
