"""A second generator implementation, registered for tests only (research R7).

Its existence is the point: with a single generator registered, the cross-generator contract
suite (tests/contract/test_generator_contract.py) would pass vacuously and prove nothing about
FR-025's swappability claim.
"""

from __future__ import annotations

from transaction_summary.domain.models import SummaryInsight
from transaction_summary.generators.base import GeneratedNarrative, SavingSuggestion


class NullGenerator:
    def generate(self, insight: SummaryInsight) -> GeneratedNarrative:
        category = insight.categories[0].category if insight.categories else None
        return GeneratedNarrative(
            narrative="(null generator output)",
            suggestion=SavingSuggestion(
                category=category,
                message="(null generator suggestion)",
                estimated_monthly_saving=None,
            ),
        )
