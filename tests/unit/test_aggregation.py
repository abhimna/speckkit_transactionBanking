from datetime import date
from decimal import Decimal

from transaction_summary.domain.aggregation import compute_totals
from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, ValidatedTransaction
from transaction_summary.domain.money import Currency, Money

GBP = Currency.from_code("GBP")


def txn(amount: str, category: Category, direction: Direction, day: int = 1) -> ValidatedTransaction:
    return ValidatedTransaction(
        date=date(2026, 3, day),
        description="test",
        amount=Money(Decimal(amount), GBP),
        category=category,
        direction=direction,
    )


class TestComputeTotals:
    def test_income_and_expenses_and_net(self):
        transactions = [
            txn("3200.00", Category.SALARY, Direction.CREDIT),
            txn("1150.00", Category.HOUSING, Direction.DEBIT),
            txn("42.10", Category.GROCERIES, Direction.DEBIT),
        ]
        totals = compute_totals(transactions, GBP)
        assert totals.income.as_string() == "3200.00"
        assert totals.expenses.as_string() == "1192.10"
        assert totals.net.as_string() == "2007.90"
        assert totals.transaction_count == 3

    def test_income_only(self):
        totals = compute_totals([txn("100.00", Category.SALARY, Direction.CREDIT)], GBP)
        assert totals.expenses.as_string() == "0.00"
        assert totals.income.as_string() == "100.00"
        assert totals.net.as_string() == "100.00"

    def test_expense_only(self):
        totals = compute_totals([txn("50.00", Category.DINING, Direction.DEBIT)], GBP)
        assert totals.income.as_string() == "0.00"
        assert totals.expenses.as_string() == "50.00"
        assert totals.net.as_string() == "-50.00"

    def test_empty_transactions(self):
        totals = compute_totals([], GBP)
        assert totals.income.as_string() == "0.00"
        assert totals.expenses.as_string() == "0.00"
        assert totals.net.as_string() == "0.00"
        assert totals.transaction_count == 0

    def test_net_negative_when_overspent(self):
        transactions = [
            txn("100.00", Category.SALARY, Direction.CREDIT),
            txn("150.00", Category.DINING, Direction.DEBIT),
        ]
        totals = compute_totals(transactions, GBP)
        assert totals.net.as_string() == "-50.00"
        assert totals.net.amount < 0
