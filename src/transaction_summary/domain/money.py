"""Money type over Decimal. No float anywhere — see Principle III of the constitution."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

_MINOR_UNITS: dict[str, int] = {
    "GBP": 2, "USD": 2, "EUR": 2, "AUD": 2, "CAD": 2, "CHF": 2, "NZD": 2,
    "SGD": 2, "HKD": 2, "ZAR": 2, "INR": 2, "BRL": 2, "MXN": 2, "SEK": 2,
    "NOK": 2, "DKK": 2, "PLN": 2, "CZK": 2,
    "JPY": 0, "KRW": 0, "VND": 0, "ISK": 0,
    "BHD": 3, "KWD": 3, "OMR": 3, "JOD": 3, "TND": 3,
}


@dataclass(frozen=True)
class Currency:
    code: str
    minor_units: int

    @classmethod
    def from_code(cls, code: str) -> Currency:
        normalised = code.strip().upper()
        if normalised not in _MINOR_UNITS:
            raise ValueError(f"'{code}' is not a recognised ISO 4217 currency code.")
        return cls(code=normalised, minor_units=_MINOR_UNITS[normalised])

    @classmethod
    def is_known(cls, code: str) -> bool:
        return isinstance(code, str) and code.strip().upper() in _MINOR_UNITS


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: Currency

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError(f"Money.amount must be a Decimal, got {type(self.amount)!r}")
        exponent = self.amount.as_tuple().exponent
        if isinstance(exponent, int) and -exponent > self.currency.minor_units:
            raise ValueError(
                f"Amount {self.amount} exceeds {self.currency.code}'s precision "
                f"of {self.currency.minor_units} decimal place(s)."
            )

    def as_string(self) -> str:
        quantized = self.amount.quantize(Decimal(1).scaleb(-self.currency.minor_units))
        return format(quantized, "f")

    def as_display_string(self) -> str:
        r"""Thousands-separated form for narrative prose only — never the API contract, whose
        Money fields must match `^-?\d+(\.\d+)?$` (see contracts/openapi.yaml)."""
        quantized = self.amount.quantize(Decimal(1).scaleb(-self.currency.minor_units))
        return format(quantized, ",f")

    def __add__(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise ValueError(
                f"Cannot add Money in different currencies: {self.currency.code} and {other.currency.code}."
            )
        return Money(self.amount + other.amount, self.currency)
