"""Fixed-shape response models (FR-023). Every field is always present; money is always a
string (constitution Principle III) — see Money.as_string(), never a raw Decimal or float."""

from __future__ import annotations

from pydantic import BaseModel


class CategoryTotalResponse(BaseModel):
    category: str
    total: str
    share_of_spending: str


class MonthlyTotalsResponse(BaseModel):
    income: str
    expenses: str
    net: str
    transaction_count: int


class SavingSuggestionResponse(BaseModel):
    category: str | None
    message: str
    estimated_monthly_saving: str | None


class ResponseMeta(BaseModel):
    generator: str
    schema_version: str = "1.0"


class SummaryResponse(BaseModel):
    month: str
    currency: str
    totals: MonthlyTotalsResponse
    categories: list[CategoryTotalResponse]
    narrative: str
    suggestion: SavingSuggestionResponse
    meta: ResponseMeta
