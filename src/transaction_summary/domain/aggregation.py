"""Pure Decimal arithmetic. No generator can reach these numbers (FR-028) — this module
produces every monetary figure in the response; generators only ever receive the result."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import (
    CategoryTotal,
    Direction,
    MonthlyTotals,
    SummaryInsight,
    ValidatedTransaction,
    YearMonth,
)
from transaction_summary.domain.money import Currency, Money

_ZERO = Decimal("0")


def compute_totals(transactions: list[ValidatedTransaction], currency: Currency) -> MonthlyTotals:
    income = _ZERO
    expenses = _ZERO
    for t in transactions:
        if t.direction == Direction.CREDIT:
            income += t.amount.amount
        else:
            expenses += t.amount.amount
    return MonthlyTotals(
        income=Money(income, currency),
        expenses=Money(expenses, currency),
        net=Money(income - expenses, currency),
        transaction_count=len(transactions),
    )


def _allocate_shares(raw_percentages: dict[Category, Decimal]) -> dict[Category, Decimal]:
    """Largest-remainder method (research R5): shares to one decimal place, summing to exactly
    100.0. Naive per-category rounding can sum to 99.9 or 100.1; this never does."""
    tenths = {cat: pct * 10 for cat, pct in raw_percentages.items()}
    floors = {cat: int(value // 1) for cat, value in tenths.items()}
    remainders = {cat: value - floors[cat] for cat, value in tenths.items()}
    deficit = 1000 - sum(floors.values())

    ordered_by_remainder = sorted(remainders.items(), key=lambda kv: (-kv[1], kv[0].value))
    bumped = {cat for cat, _ in ordered_by_remainder[:deficit]}

    return {
        cat: Decimal(floors[cat] + (1 if cat in bumped else 0)).scaleb(-1)
        for cat in raw_percentages
    }


def compute_category_breakdown(
    transactions: list[ValidatedTransaction], currency: Currency
) -> tuple[CategoryTotal, ...]:
    sums: dict[Category, Decimal] = defaultdict(lambda: _ZERO)
    for t in transactions:
        if t.direction == Direction.DEBIT:
            sums[t.category] += t.amount.amount

    if not sums:
        return ()

    total_expenses = sum(sums.values(), _ZERO)
    raw_percentages = {cat: (amount / total_expenses) * 100 for cat, amount in sums.items()}
    shares = _allocate_shares(raw_percentages)

    ordered = sorted(sums.items(), key=lambda kv: (-kv[1], kv[0].value))
    return tuple(
        CategoryTotal(category=cat, total=Money(amount, currency), share_of_spending=shares[cat])
        for cat, amount in ordered
    )


def build_summary_insight(
    month: YearMonth, currency: Currency, transactions: list[ValidatedTransaction]
) -> SummaryInsight:
    return SummaryInsight(
        month=month,
        currency=currency,
        totals=compute_totals(transactions, currency),
        categories=compute_category_breakdown(transactions, currency),
        transactions=tuple(transactions),
    )
