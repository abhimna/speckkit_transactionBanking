"""Closed category vocabulary (FR-005). Publishing lives at GET /v1/categories (FR-005b)."""

from __future__ import annotations

from enum import StrEnum


class CategoryKind(StrEnum):
    EXPENSE = "expense"
    INCOME = "income"


_EXPENSE_NAMES = (
    "groceries", "dining", "transport", "housing", "utilities",
    "entertainment", "shopping", "health", "education", "travel", "other_expense",
)
_INCOME_NAMES = ("salary", "refund", "transfer_in", "other_income")
_NON_DISCRETIONARY = {"housing", "utilities", "health", "groceries", "education"}


class Category(StrEnum):
    GROCERIES = "groceries"
    DINING = "dining"
    TRANSPORT = "transport"
    HOUSING = "housing"
    UTILITIES = "utilities"
    ENTERTAINMENT = "entertainment"
    SHOPPING = "shopping"
    HEALTH = "health"
    EDUCATION = "education"
    TRAVEL = "travel"
    OTHER_EXPENSE = "other_expense"
    SALARY = "salary"
    REFUND = "refund"
    TRANSFER_IN = "transfer_in"
    OTHER_INCOME = "other_income"

    @property
    def kind(self) -> CategoryKind:
        return CategoryKind.EXPENSE if self.value in _EXPENSE_NAMES else CategoryKind.INCOME

    @property
    def discretionary(self) -> bool:
        """Only meaningful for expense categories; income categories are never selected (research R12)."""
        return self.kind == CategoryKind.EXPENSE and self.value not in _NON_DISCRETIONARY

    @classmethod
    def is_known(cls, value: object) -> bool:
        return isinstance(value, str) and value in {c.value for c in cls}
