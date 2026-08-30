"""Assembles the summary endpoint: cap check -> validate -> construct -> aggregate ->
generate -> respond. Validation (domain/rules.py) runs to completion before any
`ValidatedTransaction` is constructed, so aggregation and generation never see invalid data."""

from __future__ import annotations

from transaction_summary.api.errors import TransactionLimitExceededError, ValidationFailedError
from transaction_summary.config import get_settings
from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.fields import field
from transaction_summary.domain.models import SummaryInsight, YearMonth
from transaction_summary.domain.money import Currency
from transaction_summary.domain.rules import validate_raw_request
from transaction_summary.domain.validation import build_validated_transaction
from transaction_summary.generators.registry import get_generator
from transaction_summary.schemas.requests import RawSummaryRequest
from transaction_summary.schemas.responses import (
    CategoryTotalResponse,
    MonthlyTotalsResponse,
    ResponseMeta,
    SavingSuggestionResponse,
    SummaryResponse,
)


def _convert(raw: RawSummaryRequest) -> SummaryInsight:
    violations = validate_raw_request(raw)
    if violations:
        raise ValidationFailedError(violations)

    month = YearMonth.parse(str(field(raw, "month")))
    currency = Currency.from_code(str(field(raw, "currency")))
    transactions_raw = field(raw, "transactions") or []
    transactions = [build_validated_transaction(t, currency) for t in transactions_raw]
    return build_summary_insight(month, currency, transactions)


def handle_summary_request(raw: RawSummaryRequest) -> SummaryResponse:
    settings = get_settings()

    transactions_raw = field(raw, "transactions")
    if isinstance(transactions_raw, list) and len(transactions_raw) > settings.transaction_limit:
        raise TransactionLimitExceededError(
            limit=settings.transaction_limit, submitted=len(transactions_raw)
        )

    insight = _convert(raw)

    generator = get_generator(settings.summary_generator)
    generated = generator.generate(insight)

    return SummaryResponse(
        month=str(insight.month),
        currency=insight.currency.code,
        totals=MonthlyTotalsResponse(
            income=insight.totals.income.as_string(),
            expenses=insight.totals.expenses.as_string(),
            net=insight.totals.net.as_string(),
            transaction_count=insight.totals.transaction_count,
        ),
        categories=[
            CategoryTotalResponse(
                category=c.category.value,
                total=c.total.as_string(),
                share_of_spending=str(c.share_of_spending),
            )
            for c in insight.categories
        ],
        narrative=generated.narrative,
        suggestion=SavingSuggestionResponse(
            category=generated.suggestion.category.value if generated.suggestion.category else None,
            message=generated.suggestion.message,
            estimated_monthly_saving=(
                generated.suggestion.estimated_monthly_saving.as_string()
                if generated.suggestion.estimated_monthly_saving
                else None
            ),
        ),
        meta=ResponseMeta(generator=settings.summary_generator, schema_version="1.0"),
    )
