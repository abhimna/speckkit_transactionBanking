"""Constructs a `ValidatedTransaction` from a raw transaction that the rule registry
(domain/rules.py) has already confirmed is free of violations.

This module originally held an interim fail-fast converter used before User Story 2's
accumulating rule registry existed. That converter is gone (T083) — once `rules.py` collects
every violation up front, there is nothing left for a second, competing validation path to do.
What remains here is pure construction: turning already-valid strings into typed domain values.
That work is unavoidable regardless of which validation strategy is used, so it stays.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from transaction_summary.domain.categories import Category
from transaction_summary.domain.fields import field
from transaction_summary.domain.models import Direction, ValidatedTransaction
from transaction_summary.domain.money import Currency, Money


def build_validated_transaction(raw: Any, currency: Currency) -> ValidatedTransaction:
    return ValidatedTransaction(
        date=date.fromisoformat(str(field(raw, "date"))),
        description=str(field(raw, "description")).strip(),
        amount=Money(Decimal(str(field(raw, "amount"))), currency),
        category=Category(field(raw, "category")),
        direction=Direction(field(raw, "direction")),
    )
