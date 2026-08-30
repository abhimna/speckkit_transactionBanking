from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction, YearMonth
from transaction_summary.domain.money import Currency, Money
from transaction_summary.generators.deterministic import DeterministicGenerator

GBP = Currency.from_code("GBP")
MONTH = YearMonth.parse("2026-03")

_JARGON = ["debit", "credit", "aggregate", "reconciliation", "variance", "ledger"]


def txn(amount, category, direction, day=1):
    return ValidatedTransaction(
        date=date(2026, 3, day), description="t", amount=Money(Decimal(amount), GBP),
        category=category, direction=direction,
    )


class TestDeterministicNarrative:
    def test_states_real_total_and_largest_category(self):
        transactions = [
            txn("3200.00", Category.SALARY, Direction.CREDIT),
            txn("1150.00", Category.HOUSING, Direction.DEBIT),
            txn("95.45", Category.DINING, Direction.DEBIT),
        ]
        insight = build_summary_insight(MONTH, GBP, transactions)
        narrative = DeterministicGenerator().generate(insight).narrative
        assert "1,245.45" in narrative
        assert "housing" in narrative

    def test_contains_no_jargon(self):
        transactions = [txn("50.00", Category.DINING, Direction.DEBIT)]
        insight = build_summary_insight(MONTH, GBP, transactions)
        narrative = DeterministicGenerator().generate(insight).narrative.lower()
        for term in _JARGON:
            assert term not in narrative, f"jargon '{term}' found in narrative"
