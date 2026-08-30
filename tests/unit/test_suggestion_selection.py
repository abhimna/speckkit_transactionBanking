"""Verifies the fix from research R12: the suggestion targets the largest DISCRETIONARY
category. Using the contracts/ example, groceries (179.85) is larger than dining (95.45), but
groceries is a necessity — the expected target is dining."""

from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction, YearMonth
from transaction_summary.domain.money import Currency, Money
from transaction_summary.generators.deterministic import DeterministicGenerator

GBP = Currency.from_code("GBP")
MONTH = YearMonth.parse("2026-03")


def txn(amount, category):
    return ValidatedTransaction(
        date=date(2026, 3, 1), description="t", amount=Money(Decimal(amount), GBP),
        category=category, direction=Direction.DEBIT,
    )


def test_suggestion_targets_dining_not_larger_groceries():
    transactions = [
        txn("1150.00", Category.HOUSING),
        txn("179.85", Category.GROCERIES),
        txn("95.45", Category.DINING),
        txn("94.00", Category.TRANSPORT),
        txn("68.90", Category.UTILITIES),
        txn("24.00", Category.ENTERTAINMENT),
    ]
    insight = build_summary_insight(MONTH, GBP, transactions)
    suggestion = DeterministicGenerator().generate(insight).suggestion
    assert suggestion.category == Category.DINING


def test_falls_back_to_largest_category_when_nothing_discretionary():
    transactions = [txn("100.00", Category.HOUSING), txn("50.00", Category.UTILITIES)]
    insight = build_summary_insight(MONTH, GBP, transactions)
    suggestion = DeterministicGenerator().generate(insight).suggestion
    assert suggestion.category == Category.HOUSING
