import random
from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import compute_category_breakdown
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction
from transaction_summary.domain.money import Currency, Money

GBP = Currency.from_code("GBP")
_EXPENSE_CATEGORIES = [c for c in Category if c.kind.value == "expense"]


def txn(amount: str, category: Category) -> ValidatedTransaction:
    return ValidatedTransaction(
        date=date(2026, 3, 1), description="test", amount=Money(Decimal(amount), GBP),
        category=category, direction=Direction.DEBIT,
    )


class TestShareAllocation:
    def test_shares_sum_to_exactly_100(self):
        breakdown = compute_category_breakdown(
            [
                txn("1150.00", Category.HOUSING),
                txn("179.85", Category.GROCERIES),
                txn("95.45", Category.DINING),
                txn("94.00", Category.TRANSPORT),
                txn("68.90", Category.UTILITIES),
                txn("24.00", Category.ENTERTAINMENT),
            ],
            GBP,
        )
        assert sum(c.share_of_spending for c in breakdown) == Decimal("100.0")

    def test_shares_sum_to_100_across_randomised_splits(self):
        rng = random.Random(42)
        for _ in range(200):
            n = rng.randint(1, 8)
            categories = rng.sample(_EXPENSE_CATEGORIES, k=min(n, len(_EXPENSE_CATEGORIES)))
            transactions = [
                txn(f"{rng.randint(1, 99999)}.{rng.randint(0, 99):02d}", cat) for cat in categories
            ]
            breakdown = compute_category_breakdown(transactions, GBP)
            assert sum(c.share_of_spending for c in breakdown) == Decimal("100.0")

    def test_share_has_one_decimal_place_formatting(self):
        breakdown = compute_category_breakdown([txn("50.00", Category.DINING)], GBP)
        assert str(breakdown[0].share_of_spending) == "100.0"
