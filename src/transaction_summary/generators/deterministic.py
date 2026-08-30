"""Default generator. Composes prose from already-computed aggregates only — no randomness,
no time-dependent input — which is what makes it deterministic (FR-027)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from transaction_summary.domain.categories import Category
from transaction_summary.domain.models import Direction, SummaryInsight
from transaction_summary.domain.money import Money
from transaction_summary.generators.base import GeneratedNarrative, SavingSuggestion

_SUGGESTION_FRACTION = Decimal("0.25")


def _display_category(category: Category) -> str:
    """'other_expense' reads as 'other expense' in prose; everything else is unaffected."""
    return category.value.replace("_", " ")


class DeterministicGenerator:
    def generate(self, insight: SummaryInsight) -> GeneratedNarrative:
        return GeneratedNarrative(
            narrative=self._narrative(insight),
            suggestion=self._suggestion(insight),
        )

    def _narrative(self, insight: SummaryInsight) -> str:
        totals = insight.totals
        code = insight.currency.code
        month = insight.month.as_long_string()

        if totals.transaction_count == 0:
            return f"You had no transactions recorded for {month}."

        net = totals.net
        if net.amount >= 0:
            position = f"leaving you {net.as_display_string()} {code} better off than you started"
        else:
            position = (
                f"which means you spent {Money(-net.amount, net.currency).as_display_string()} "
                f"{code} more than you received"
            )

        parts = [
            f"In {month} you received {totals.income.as_display_string()} {code} and spent "
            f"{totals.expenses.as_display_string()} {code}, {position}."
        ]

        if insight.categories:
            top = insight.categories[0]
            parts.append(
                f"Your biggest outgoing was {_display_category(top.category)} at "
                f"{top.total.as_display_string()} {code}, which was {top.share_of_spending}% of "
                "everything you spent."
            )
            if len(insight.categories) > 1:
                second = insight.categories[1]
                parts.append(
                    f"After that came {_display_category(second.category)} at "
                    f"{second.total.as_display_string()} {code}, across "
                    f"{totals.transaction_count} transactions in total."
                )
            else:
                parts.append(f"That covered {totals.transaction_count} transactions in total.")
        else:
            parts.append(
                f"You had no spending to report, across {totals.transaction_count} "
                "transactions in total."
            )

        return " ".join(parts)

    def _suggestion(self, insight: SummaryInsight) -> SavingSuggestion:
        if not insight.categories:
            return SavingSuggestion(
                category=None,
                message=(
                    "You had no spending to review this month, so there's nothing to suggest "
                    "cutting back on yet."
                ),
                estimated_monthly_saving=None,
            )

        discretionary = [c for c in insight.categories if c.category.discretionary]
        target = discretionary[0] if discretionary else insight.categories[0]

        saving_amount = (target.total.amount * _SUGGESTION_FRACTION).quantize(
            Decimal(1).scaleb(-target.total.currency.minor_units), rounding=ROUND_HALF_UP
        )
        saving = Money(saving_amount, target.total.currency)

        count = sum(
            1
            for t in insight.transactions
            if t.direction == Direction.DEBIT and t.category == target.category
        )

        plural = "s" if count != 1 else ""
        message = (
            f"You spent {target.total.as_display_string()} {insight.currency.code} on "
            f"{_display_category(target.category)} across {count} transaction{plural} this "
            f"month. Bringing that down by a quarter would leave you with about "
            f"{saving.as_display_string()} {insight.currency.code} more at the end of next month."
        )
        return SavingSuggestion(
            category=target.category, message=message, estimated_monthly_saving=saving
        )
