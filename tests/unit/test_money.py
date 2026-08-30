from decimal import Decimal

import pytest

from transaction_summary.domain.money import Currency, Money


class TestCurrency:
    def test_known_currency_has_expected_minor_units(self):
        assert Currency.from_code("GBP").minor_units == 2
        assert Currency.from_code("JPY").minor_units == 0
        assert Currency.from_code("KWD").minor_units == 3

    def test_unknown_currency_code_rejected(self):
        with pytest.raises(ValueError, match="GBX"):
            Currency.from_code("GBX")

    def test_currency_code_is_normalised_upper(self):
        assert Currency.from_code("gbp") == Currency.from_code("GBP")


class TestMoney:
    def test_canonical_string_formatting_pads_to_minor_units(self):
        gbp = Currency.from_code("GBP")
        assert Money(Decimal("1875.4"), gbp).as_string() == "1875.40"
        assert Money(Decimal("0"), gbp).as_string() == "0.00"

    def test_jpy_has_no_decimal_places(self):
        jpy = Currency.from_code("JPY")
        assert Money(Decimal("1000"), jpy).as_string() == "1000"

    def test_kwd_has_three_decimal_places(self):
        kwd = Currency.from_code("KWD")
        assert Money(Decimal("1.234"), kwd).as_string() == "1.234"

    def test_negative_amount_allowed_for_aggregate_figures(self):
        gbp = Currency.from_code("GBP")
        m = Money(Decimal("-320.15"), gbp)
        assert m.as_string() == "-320.15"

    def test_exceeding_minor_units_precision_rejected(self):
        gbp = Currency.from_code("GBP")
        with pytest.raises(ValueError, match="precision"):
            Money(Decimal("1.234"), gbp)

    def test_arithmetic_across_currencies_raises(self):
        gbp = Currency.from_code("GBP")
        usd = Currency.from_code("USD")
        with pytest.raises(ValueError, match="currenc"):
            Money(Decimal("1.00"), gbp) + Money(Decimal("1.00"), usd)

    def test_same_currency_addition(self):
        gbp = Currency.from_code("GBP")
        total = Money(Decimal("1.50"), gbp) + Money(Decimal("2.50"), gbp)
        assert total.as_string() == "4.00"
