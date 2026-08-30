"""Individual validation rules (FR-013, FR-014). Each rule is independently testable; the
registry in domain/validation.py runs every one of them without short-circuiting (research R3)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from transaction_summary.domain.categories import Category, CategoryKind
from transaction_summary.domain.fields import field
from transaction_summary.domain.models import Direction, YearMonth
from transaction_summary.domain.money import Currency
from transaction_summary.domain.violations import Violation

_DESCRIPTION_MAX_LENGTH = 500
_REQUIRED_TRANSACTION_FIELDS = ("date", "description", "amount", "category", "direction")


def _validate_request_level(raw: object) -> list[Violation]:
    violations: list[Violation] = []

    month_value = field(raw, "month")
    month_valid = isinstance(month_value, str)
    if month_valid:
        try:
            YearMonth.parse(month_value)
        except ValueError:
            month_valid = False
    if not month_valid:
        violations.append(
            Violation(
                index=None,
                field="month",
                code="month_malformed",
                message=f"'{month_value}' is not a valid month. Expected format is YYYY-MM, e.g. '2026-03'.",
            )
        )

    currency_value = field(raw, "currency")
    if not (isinstance(currency_value, str) and Currency.is_known(currency_value)):
        violations.append(
            Violation(
                index=None,
                field="currency",
                code="currency_unknown",
                message=f"'{currency_value}' is not a recognised ISO 4217 currency code.",
            )
        )

    transactions_value = field(raw, "transactions")
    if not isinstance(transactions_value, list):
        violations.append(
            Violation(
                index=None,
                field="transactions",
                code="transactions_not_a_list",
                message="'transactions' must be a list of transaction objects.",
            )
        )

    return violations


def _validate_transaction(raw_txn: object, index: int, currency: Currency | None) -> list[Violation]:
    violations: list[Violation] = []

    for name in _REQUIRED_TRANSACTION_FIELDS:
        if field(raw_txn, name) in (None, ""):
            violations.append(
                Violation(
                    index=index,
                    field=name,
                    code="field_missing",
                    message=f"'{name}' is required and was missing or empty.",
                )
            )

    raw_date = field(raw_txn, "date")
    if raw_date not in (None, ""):
        try:
            date.fromisoformat(str(raw_date))
        except (ValueError, TypeError):
            violations.append(
                Violation(
                    index=index,
                    field="date",
                    code="date_invalid",
                    message=f"'{raw_date}' is not a real calendar date. Use YYYY-MM-DD.",
                )
            )

    raw_description = field(raw_txn, "description")
    if isinstance(raw_description, str) and raw_description != "":
        if not raw_description.strip():
            violations.append(
                Violation(
                    index=index,
                    field="description",
                    code="description_empty",
                    message="Description must not be empty.",
                )
            )
        elif len(raw_description) > _DESCRIPTION_MAX_LENGTH:
            violations.append(
                Violation(
                    index=index,
                    field="description",
                    code="description_too_long",
                    message=f"Description exceeds the maximum length of {_DESCRIPTION_MAX_LENGTH} characters.",
                )
            )

    raw_amount = field(raw_txn, "amount")
    if raw_amount not in (None, ""):
        parsed_amount: Decimal | None = None
        try:
            parsed_amount = Decimal(str(raw_amount))
        except InvalidOperation:
            violations.append(
                Violation(
                    index=index,
                    field="amount",
                    code="amount_not_a_number",
                    message=f"'{raw_amount}' is not a valid number.",
                )
            )
        if parsed_amount is not None:
            if parsed_amount <= 0:
                violations.append(
                    Violation(
                        index=index,
                        field="amount",
                        code="amount_not_positive",
                        message=(
                            f"Amount must be greater than zero. Received '{raw_amount}'. Use "
                            "direction 'debit' to indicate money going out rather than a negative amount."
                        ),
                    )
                )
            elif currency is not None:
                exponent = parsed_amount.as_tuple().exponent
                if isinstance(exponent, int) and -exponent > currency.minor_units:
                    violations.append(
                        Violation(
                            index=index,
                            field="amount",
                            code="amount_precision_exceeded",
                            message=(
                                f"Amount '{raw_amount}' has more decimal places than {currency.code} "
                                f"allows ({currency.minor_units})."
                            ),
                        )
                    )

    raw_category = field(raw_txn, "category")
    category: Category | None = None
    if raw_category not in (None, ""):
        if Category.is_known(raw_category):
            category = Category(raw_category)
        else:
            violations.append(
                Violation(
                    index=index,
                    field="category",
                    code="category_unknown",
                    message=(
                        f"'{raw_category}' is not in the accepted vocabulary. "
                        "See GET /v1/categories for the full list."
                    ),
                )
            )

    raw_direction = field(raw_txn, "direction")
    direction: Direction | None = None
    if raw_direction not in (None, ""):
        if raw_direction in {d.value for d in Direction}:
            direction = Direction(raw_direction)
        else:
            violations.append(
                Violation(
                    index=index,
                    field="direction",
                    code="direction_invalid",
                    message=f"'{raw_direction}' is not a valid direction. Use 'credit' or 'debit'.",
                )
            )

    if category is not None and direction is not None:
        expected_kind = CategoryKind.INCOME if direction == Direction.CREDIT else CategoryKind.EXPENSE
        if category.kind != expected_kind:
            # Both CategoryKind values ("income", "expense") start with a vowel sound.
            violations.append(
                Violation(
                    index=index,
                    field="direction",
                    code="direction_category_mismatch",
                    message=(
                        f"Direction '{direction.value}' contradicts category '{category.value}', "
                        f"which is an {category.kind.value} category."
                    ),
                )
            )

    return violations


def validate_raw_request(raw: object) -> list[Violation]:
    """Runs every rule against every transaction and collects all results — no short-circuiting
    (FR-011, FR-012). This is what makes SC-004 (no second rejection for a pre-existing defect)
    achievable."""
    violations = _validate_request_level(raw)

    currency_value = field(raw, "currency")
    currency: Currency | None = None
    if isinstance(currency_value, str) and Currency.is_known(currency_value):
        currency = Currency.from_code(currency_value)

    transactions_value = field(raw, "transactions")
    if isinstance(transactions_value, list):
        for index, raw_txn in enumerate(transactions_value):
            violations.extend(_validate_transaction(raw_txn, index, currency))

    return sorted(violations, key=lambda v: (v.index if v.index is not None else -1, v.field))
