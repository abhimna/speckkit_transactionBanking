
from datetime import date

import pytest

from transaction_summary.domain.models import Direction, YearMonth


class TestDirection:
    def test_two_members_only(self):
        assert {d.value for d in Direction} == {"credit", "debit"}


class TestYearMonth:
    def test_parses_valid_month(self):
        ym = YearMonth.parse("2026-03")
        assert ym.year == 2026
        assert ym.month == 3

    def test_str_round_trips(self):
        assert str(YearMonth.parse("2026-03")) == "2026-03"

    def test_pads_single_digit_month(self):
        assert str(YearMonth.parse("2026-01")) == "2026-01"

    def test_rejects_month_13(self):
        with pytest.raises(ValueError):
            YearMonth.parse("2026-13")

    def test_rejects_malformed_string(self):
        with pytest.raises(ValueError):
            YearMonth.parse("March 2026")

    def test_rejects_month_zero(self):
        with pytest.raises(ValueError):
            YearMonth.parse("2026-00")


class TestValidatedTransactionInvariants:
    """ValidatedTransaction is meant to be constructible only via already-validated data
    (data-model.md), but it defensively enforces its own invariants regardless of caller —
    these tests exercise that defense-in-depth directly, since the normal API path never
    reaches an inconsistent construction (domain/rules.py rejects it first)."""

    def test_rejects_direction_category_mismatch_on_direct_construction(self):
        from decimal import Decimal

        from transaction_summary.domain.categories import Category
        from transaction_summary.domain.money import Currency, Money

        with pytest.raises(ValueError, match="contradicts"):
            from transaction_summary.domain.models import ValidatedTransaction

            ValidatedTransaction(
                date=date(2026, 3, 1),
                description="x",
                amount=Money(Decimal("10.00"), Currency.from_code("GBP")),
                category=Category.SALARY,
                direction=Direction.DEBIT,
            )

    def test_rejects_empty_description_on_direct_construction(self):
        from decimal import Decimal

        from transaction_summary.domain.categories import Category
        from transaction_summary.domain.models import ValidatedTransaction
        from transaction_summary.domain.money import Currency, Money

        with pytest.raises(ValueError, match="Description"):
            ValidatedTransaction(
                date=date(2026, 3, 1),
                description="   ",
                amount=Money(Decimal("10.00"), Currency.from_code("GBP")),
                category=Category.DINING,
                direction=Direction.DEBIT,
            )

    def test_credit_income_mismatch_message_uses_correct_article(self):
        from decimal import Decimal

        from transaction_summary.domain.categories import Category
        from transaction_summary.domain.models import ValidatedTransaction
        from transaction_summary.domain.money import Currency, Money

        with pytest.raises(ValueError, match="which is an expense category"):
            ValidatedTransaction(
                date=date(2026, 3, 1),
                description="x",
                amount=Money(Decimal("10.00"), Currency.from_code("GBP")),
                category=Category.DINING,
                direction=Direction.CREDIT,
            )


class TestYearMonthLongString:
    def test_as_long_string_gives_full_month_name(self):
        assert YearMonth.parse("2026-03").as_long_string() == "March 2026"

    def test_as_long_string_handles_january(self):
        assert YearMonth.parse("2026-01").as_long_string() == "January 2026"
