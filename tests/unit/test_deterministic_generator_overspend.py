from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction, YearMonth
from transaction_summary.domain.money import Currency, Money
from transaction_summary.generators.deterministic import DeterministicGenerator

GBP = Currency.from_code("GBP")
MONTH = YearMonth.parse("2026-03")


def test_narrative_states_overspend_plainly():
    transactions = [
        ValidatedTransaction(date=date(2026, 3, 1), description="t", amount=Money(Decimal("100.00"), GBP), category=Category.SALARY, direction=Direction.CREDIT),
        ValidatedTransaction(date=date(2026, 3, 2), description="t", amount=Money(Decimal("150.00"), GBP), category=Category.DINING, direction=Direction.DEBIT),
    ]
    insight = build_summary_insight(MONTH, GBP, transactions)
    narrative = DeterministicGenerator().generate(insight).narrative.lower()
    assert "more than you received" in narrative or "spent" in narrative
    assert "50.00" in DeterministicGenerator().generate(insight).narrative
