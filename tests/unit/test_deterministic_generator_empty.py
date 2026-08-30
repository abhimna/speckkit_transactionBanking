from transaction_summary.domain.aggregation import build_summary_insight
from transaction_summary.domain.models import YearMonth
from transaction_summary.domain.money import Currency
from transaction_summary.generators.deterministic import DeterministicGenerator

GBP = Currency.from_code("GBP")
MONTH = YearMonth.parse("2026-03")


def test_no_expenses_produces_sensible_output_not_empty():
    insight = build_summary_insight(MONTH, GBP, [])
    result = DeterministicGenerator().generate(insight)
    assert result.narrative
    assert result.suggestion.category is None
    assert result.suggestion.message
    assert result.suggestion.estimated_monthly_saving is None
