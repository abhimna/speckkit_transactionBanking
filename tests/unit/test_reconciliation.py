import random
from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction, YearMonth
from transaction_summary.domain.money import Currency, Money

GBP = Currency.from_code("GBP")
_EXPENSE_CATEGORIES = [c for c in Category if c.kind.value == "expense"]
_INCOME_CATEGORIES = [c for c in Category if c.kind.value == "income"]
MONTH = YearMonth.parse("2026-03")


class TestReconciliationInvariants:
    def test_net_equals_income_minus_expenses(self):
        rng = random.Random(7)
        for _ in range(100):
            transactions = []
            for _ in range(rng.randint(0, 20)):
                amount = Decimal(f"{rng.randint(1, 9999)}.{rng.randint(0, 99):02d}")
                if rng.random() < 0.3:
                    cat = rng.choice(_INCOME_CATEGORIES)
                    direction = Direction.CREDIT
                else:
                    cat = rng.choice(_EXPENSE_CATEGORIES)
                    direction = Direction.DEBIT
                transactions.append(
                    ValidatedTransaction(
                        date=date(2026, 3, 1), description="t", amount=Money(amount, GBP),
                        category=cat, direction=direction,
                    )
                )
            insight = build_summary_insight(MONTH, GBP, transactions)
            assert insight.totals.net.amount == insight.totals.income.amount - insight.totals.expenses.amount

    def test_category_totals_sum_to_expenses(self):
        rng = random.Random(11)
        for _ in range(100):
            transactions = [
                ValidatedTransaction(
                    date=date(2026, 3, 1), description="t",
                    amount=Money(Decimal(f"{rng.randint(1, 9999)}.{rng.randint(0, 99):02d}"), GBP),
                    category=rng.choice(_EXPENSE_CATEGORIES), direction=Direction.DEBIT,
                )
                for _ in range(rng.randint(1, 15))
            ]
            insight = build_summary_insight(MONTH, GBP, transactions)
            category_sum = sum((c.total.amount for c in insight.categories), Decimal("0"))
            assert category_sum == insight.totals.expenses.amount
