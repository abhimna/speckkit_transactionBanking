"""Parameterised over every registered generator (research R7). Only universal invariants are
asserted here — determinism is deliberately NOT one of them, since a sampling LLM generator
would legitimately fail it, and a suite that blocks the swap it exists to enable defeats itself.
"""

from datetime import date
from decimal import Decimal

import pytest

from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction, YearMonth
from transaction_summary.domain.money import Currency, Money
from transaction_summary.generators.registry import available, get_generator

GBP = Currency.from_code("GBP")
MONTH = YearMonth.parse("2026-03")


def _insight_with_spending():
    transactions = [
        ValidatedTransaction(date=date(2026, 3, 1), description="t", amount=Money(Decimal("3200.00"), GBP), category=Category.SALARY, direction=Direction.CREDIT),
        ValidatedTransaction(date=date(2026, 3, 2), description="t", amount=Money(Decimal("95.45"), GBP), category=Category.DINING, direction=Direction.DEBIT),
    ]
    return build_summary_insight(MONTH, GBP, transactions)


@pytest.fixture(params=available())
def generator(request):
    return get_generator(request.param)


def test_at_least_two_generators_are_registered():
    assert len(available()) >= 2, "a single generator makes this suite vacuous (research R7)"


def test_narrative_is_non_empty(generator):
    result = generator.generate(_insight_with_spending())
    assert result.narrative


def test_exactly_one_suggestion_present(generator):
    result = generator.generate(_insight_with_spending())
    assert result.suggestion is not None


def test_suggestion_category_present_in_input_when_spending_exists(generator):
    insight = _insight_with_spending()
    result = generator.generate(insight)
    input_categories = {c.category for c in insight.categories}
    assert result.suggestion.category in input_categories
