from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import compute_category_breakdown
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction
from transaction_summary.domain.money import Currency, Money

GBP = Currency.from_code("GBP")


def txn(amount: str, category: Category, direction: Direction = Direction.DEBIT) -> ValidatedTransaction:
    return ValidatedTransaction(
        date=date(2026, 3, 1), description="test", amount=Money(Decimal(amount), GBP),
        category=category, direction=direction,
    )


class TestCategoryBreakdown:
    def test_same_category_transactions_merge(self):
        breakdown = compute_category_breakdown(
            [txn("10.00", Category.DINING), txn("20.00", Category.DINING)], GBP
        )
        assert len(breakdown) == 1
        assert breakdown[0].category == Category.DINING
        assert breakdown[0].total.as_string() == "30.00"

    def test_ordered_descending_by_total(self):
        breakdown = compute_category_breakdown(
            [
                txn("10.00", Category.DINING),
                txn("100.00", Category.HOUSING),
                txn("50.00", Category.TRANSPORT),
            ],
            GBP,
        )
        assert [c.category for c in breakdown] == [Category.HOUSING, Category.TRANSPORT, Category.DINING]

    def test_tie_broken_by_category_key_ascending(self):
        breakdown = compute_category_breakdown(
            [txn("10.00", Category.TRANSPORT), txn("10.00", Category.DINING)], GBP
        )
        assert [c.category for c in breakdown] == [Category.DINING, Category.TRANSPORT]

    def test_income_never_appears_in_breakdown(self):
        breakdown = compute_category_breakdown(
            [txn("10.00", Category.DINING), txn("500.00", Category.SALARY, Direction.CREDIT)], GBP
        )
        assert len(breakdown) == 1
        assert breakdown[0].category == Category.DINING

    def test_empty_when_no_expenses(self):
        breakdown = compute_category_breakdown(
            [txn("500.00", Category.SALARY, Direction.CREDIT)], GBP
        )
        assert breakdown == ()

    def test_single_category_gets_full_share(self):
        breakdown = compute_category_breakdown([txn("10.00", Category.DINING)], GBP)
        assert breakdown[0].share_of_spending == Decimal("100.0")
