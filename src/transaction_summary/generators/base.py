"""The generator contract (FR-025, FR-026, FR-028). A generator receives a `SummaryInsight`
and returns prose only — there is no path from here back into the response's monetary figures."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import SummaryInsight
from transaction_summary.domain.money import Money


@dataclass(frozen=True)
class SavingSuggestion:
    category: Category | None
    message: str
    estimated_monthly_saving: Money | None


@dataclass(frozen=True)
class GeneratedNarrative:
    narrative: str
    suggestion: SavingSuggestion


class SummaryGenerator(Protocol):
    def generate(self, insight: SummaryInsight) -> GeneratedNarrative: ...
