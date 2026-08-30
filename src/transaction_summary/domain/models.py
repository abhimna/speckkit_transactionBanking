"""Frozen domain models. See data-model.md for the full picture and requirement traceability."""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from transaction_summary.domain.categories import Category, CategoryKind
from transaction_summary.domain.money import Currency, Money

_YEAR_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")


class Direction(StrEnum):
    CREDIT = "credit"
    DEBIT = "debit"


@dataclass(frozen=True)
class YearMonth:
    year: int
    month: int

    def __post_init__(self) -> None:
        if not (1 <= self.month <= 12):
            raise ValueError(f"Month must be between 01 and 12, got {self.month:02d}.")

    @classmethod
    def parse(cls, value: str) -> YearMonth:
        match = _YEAR_MONTH_RE.match(value) if isinstance(value, str) else None
        if not match:
            raise ValueError(f"'{value}' is not a valid month. Expected format is YYYY-MM, e.g. '2026-03'.")
        return cls(year=int(match.group(1)), month=int(match.group(2)))

    def __str__(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"

    def as_long_string(self) -> str:
        """Human-readable form for prose, e.g. 'March 2026'. `str()` stays 'YYYY-MM' for the
        API contract; a customer-facing narrative should never say 'In 2026-03 you spent...'."""
        return f"{calendar.month_name[self.month]} {self.year}"


@dataclass(frozen=True)
class ValidatedTransaction:
    date: date
    description: str
    amount: Money
    category: Category
    direction: Direction

    def __post_init__(self) -> None:
        if self.amount.amount <= 0:
            raise ValueError("Transaction amount must be strictly positive; direction carries the sign.")
        expected_kind = CategoryKind.INCOME if self.direction == Direction.CREDIT else CategoryKind.EXPENSE
        if self.category.kind != expected_kind:
            # Both CategoryKind values ("income", "expense") start with a vowel sound.
            raise ValueError(
                f"Direction '{self.direction}' contradicts category '{self.category}', "
                f"which is an {self.category.kind} category."
            )
        if not self.description.strip():
            raise ValueError("Description must not be empty.")


@dataclass(frozen=True)
class CategoryTotal:
    category: Category
    total: Money
    share_of_spending: Decimal


@dataclass(frozen=True)
class MonthlyTotals:
    income: Money
    expenses: Money
    net: Money
    transaction_count: int


@dataclass(frozen=True)
class SummaryInsight:
    """The complete and only input a generator receives (FR-026). No route to anything else."""

    month: YearMonth
    currency: Currency
    totals: MonthlyTotals
    categories: tuple[CategoryTotal, ...]
    transactions: tuple[ValidatedTransaction, ...]
