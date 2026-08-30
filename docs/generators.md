# Writing a summary generator

The narrative paragraph and saving suggestion are produced by a pluggable `SummaryGenerator`, selected
at startup by the `SUMMARY_GENERATOR` environment variable. This is the seam intended for a future
LLM-based summarizer (see `specs/001-transaction-summary-api/research.md`, decision R6).

## The contract

```python
class SummaryGenerator(Protocol):
    def generate(self, insight: SummaryInsight) -> GeneratedNarrative: ...
```

`SummaryInsight` (`transaction_summary.domain.models`) is the **only** input your generator receives:
the requested month, the currency, the already-computed totals, the ordered category breakdown, and
the validated transactions. There is no database handle, no request object, and no way to reach the
response builder. This is deliberate — see FR-026 and FR-028 in `spec.md`.

`GeneratedNarrative` is the only output:

```python
class SavingSuggestion:
    category: Category | None
    message: str
    estimated_monthly_saving: Money | None

class GeneratedNarrative:
    narrative: str
    suggestion: SavingSuggestion
```

**Your generator cannot change a single monetary figure in the response.** Every number — category
totals, income, expenses, net, shares — is computed by `domain/aggregation.py` before your generator
ever runs. You only produce prose and pick which category the suggestion points at.

## Implementing one

```python
# my_llm_generator.py
from transaction_summary.domain.models import SummaryInsight
from transaction_summary.generators.base import GeneratedNarrative, SavingSuggestion

class MyLLMGenerator:
    def generate(self, insight: SummaryInsight) -> GeneratedNarrative:
        narrative = call_your_llm(insight)  # build a prompt from insight's fields
        suggestion = SavingSuggestion(
            category=pick_a_category(insight),  # must be a category present in insight.categories
            message=...,
            estimated_monthly_saving=None,  # or a Money value in insight.currency
        )
        return GeneratedNarrative(narrative=narrative, suggestion=suggestion)
```

No import from this codebase's base class is required — `SummaryGenerator` is a `Protocol`
(structural typing), so anything with a matching `generate` method satisfies it.

Register it:

```python
from transaction_summary.generators.registry import register
register("my-llm", MyLLMGenerator)
```

Then select it with `SUMMARY_GENERATOR=my-llm`.

## What the contract test suite will demand of it

`tests/contract/test_generator_contract.py` runs against **every** registered generator automatically.
It asserts:

- `narrative` is non-empty
- exactly one `suggestion` is returned
- when the input has any spending, `suggestion.category` is a category that actually appears in
  `insight.categories` — you cannot suggest cutting spending in a category the customer didn't spend in

It deliberately does **not** assert that your output is deterministic. `DeterministicGenerator` is
tested for that separately (`tests/unit/test_determinism.py`), because it is required to be
byte-identical on identical input (FR-027). An LLM-based generator is not held to that standard, and
the suite is written so adding one doesn't require weakening this guarantee for the default.

Before registering a new generator for real use, also add it to
`tests/support/` or wherever your test suite constructs the registry fixture, so the parameterised
contract suite picks it up. See `tests/support/null_generator.py` for the minimal example used to keep
this suite meaningful (research R7: a single registered generator would make it pass vacuously).

## A design constraint worth knowing about

`Category.discretionary` (`domain/categories.py`) marks which expense categories are considered
necessities (`housing`, `utilities`, `health`, `groceries`, `education`) versus discretionary spending.
`DeterministicGenerator` uses this to avoid suggesting a customer "spend less on rent" just because
housing happens to be their largest expense category — see research R12 for the full reasoning. If your
generator selects a suggestion category itself, consider whether it should respect the same distinction;
nothing enforces that it must, but the contract test's "category present in the input" check does not
protect against a generator that technically satisfies the contract while giving unhelpful advice.
