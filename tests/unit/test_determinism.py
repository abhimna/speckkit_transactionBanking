from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction, YearMonth
from transaction_summary.domain.money import Currency, Money
from transaction_summary.generators.deterministic import DeterministicGenerator

GBP = Currency.from_code("GBP")
MONTH = YearMonth.parse("2026-03")


def test_100_consecutive_runs_produce_byte_identical_output():
    transactions = [
        ValidatedTransaction(date=date(2026, 3, 1), description="t", amount=Money(Decimal("3200.00"), GBP), category=Category.SALARY, direction=Direction.CREDIT),
        ValidatedTransaction(date=date(2026, 3, 2), description="t", amount=Money(Decimal("95.45"), GBP), category=Category.DINING, direction=Direction.DEBIT),
    ]
    insight = build_summary_insight(MONTH, GBP, transactions)
    generator = DeterministicGenerator()
    results = {(r.narrative, r.suggestion.message) for r in (generator.generate(insight) for _ in range(100))}
    assert len(results) == 1
