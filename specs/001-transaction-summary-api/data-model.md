# Phase 1 Data Model: Transaction Summary API

**Date**: 2026-08-30 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

All domain types are **frozen** (immutable after construction). A generator receives aggregates it
cannot alter, which is what makes FR-028 structurally true rather than a convention.

Nothing here is persisted. These are request-scoped types only (FR-029).

---

## Layering

```text
JSON request
    │
    ▼
RawSummaryRequest / RawTransaction     schemas/requests.py   permissive, shape only
    │
    ▼  domain/validation.py  — all rules, all violations collected
    │
    ├── failure ──► list[ValidationViolation] ──► error envelope (HTTP 422)
    │
    ▼  success
ValidatedTransaction (frozen)          domain/models.py
    │
    ▼  domain/aggregation.py  — pure Decimal arithmetic
    │
MonthlyTotals + list[CategoryTotal] ──► SummaryInsight (frozen)
    │
    ▼  generators/*  — prose only, no figures
    │
GeneratedNarrative
    │
    ▼  schemas/responses.py  — figures from aggregation, prose from generator
JSON response
```

The one-way arrow from aggregation to generator is the load-bearing part of this diagram. Figures flow
into the generator and prose flows out; no path exists for a generator to write a number into the
response.

---

## Boundary types (`schemas/requests.py`)

Deliberately permissive. These check JSON shape and nothing else — every business rule lives in the
rule registry (research R3). If a field is the wrong type, it arrives as-is and the rule registry
reports it, so that a type error and a semantic error on the same transaction are both surfaced.

### `RawTransaction`

| Field | Boundary type | Notes |
|-------|---------------|-------|
| `date` | `Any` | Parsed and range-checked by rules, not here |
| `description` | `Any` | |
| `amount` | `Any` | Accepted as string or number; converted to `Decimal` by rule |
| `category` | `Any` | Membership checked by rule |
| `direction` | `Any` | `credit` / `debit` checked by rule |

### `RawSummaryRequest`

| Field | Boundary type | Notes |
|-------|---------------|-------|
| `month` | `Any` | `YYYY-MM` format checked by rule |
| `currency` | `Any` | ISO 4217 checked by rule |
| `transactions` | `list[RawTransaction]` | Must be a list; cap checked before per-item rules |

---

## Domain types (`domain/`)

### `Category` — `domain/categories.py`

A `StrEnum` with a `kind` of `EXPENSE` or `INCOME` attached to each member. Closed vocabulary (FR-005).

| Kind | Members |
|------|---------|
| Expense | `groceries`, `dining`, `transport`, `housing`, `utilities`, `entertainment`, `shopping`, `health`, `education`, `travel`, `other_expense` |
| Income | `salary`, `refund`, `transfer_in`, `other_income` |

Each expense member additionally carries a `discretionary` flag. `housing`, `utilities`, `health`,
`groceries`, and `education` are non-discretionary (necessities); the rest — `dining`, `transport`,
`entertainment`, `shopping`, `travel`, `other_expense` — are discretionary. This drives suggestion selection (research R12) and
lives on the vocabulary rather than inside any generator, so every generator inherits the same
grounding.

**Rules**: membership is exhaustive — a value outside the enum is a validation error naming the value
(FR-005). Adding a member is backward-compatible; removing or renaming one is a breaking change
requiring a new API version (FR-005c). Published at `GET /v1/categories` (FR-005b).

### `Direction` — `domain/models.py`

`StrEnum` with exactly two members: `credit` (money in) and `debit` (money out). Direction alone
determines which side of the ledger a transaction falls on; the amount's sign never does (FR-007a).

### `Money` — `domain/money.py`

Wraps a `Decimal` amount with a `Currency`. Frozen.

**Rules**:
- Backed by `Decimal`. `float` is forbidden in this module and the ban is enforced by a unit test and
  a lint rule (Principle III).
- Exponent must not exceed the currency's minor units (research R8). Over-precise values are rejected,
  never rounded.
- Arithmetic between different currencies raises; FR-008 makes this unreachable in practice, but the
  type refuses to be the place where a mixed-currency bug survives.
- Serialises to a canonical string padded to the currency's minor units — `"1875.40"`, never
  `"1875.4"`. SC-007's byte-identical guarantee depends on this being canonical.

### `Currency` — `domain/money.py`

ISO 4217 alphabetic code plus minor-unit exponent, drawn from a curated map (research R8). Unknown
codes are a validation error.

### `ValidatedTransaction` — `domain/models.py`

Frozen. **Constructible only as the output of the validation pass** — no code path builds one from
unchecked input.

| Field | Type | Rules |
|-------|------|-------|
| `date` | `datetime.date` | A real calendar date. **Not** range-checked against `month` — FR-006 makes the month a label, never a filter |
| `description` | `str` | Non-empty after trimming. Length-capped. Any script accepted |
| `amount` | `Money` | Strictly positive (FR-007a); zero and negative are rejected |
| `category` | `Category` | Member of the vocabulary |
| `direction` | `Direction` | Must agree with `category.kind` — expense category on a credit, or income category on a debit, is a violation (FR-007b) |

### `CategoryTotal` — `domain/models.py`

Frozen. One row of the breakdown.

| Field | Type | Rules |
|-------|------|-------|
| `category` | `Category` | Always an expense category — income never appears in the breakdown (FR-016) |
| `total` | `Money` | Sum of debit amounts in this category |
| `share_of_spending` | `Decimal` | Percentage to one decimal place |

**Invariants**: only categories with at least one debit transaction appear. Rows are ordered by
`total` descending, ties broken by category key ascending for determinism (FR-018). Shares sum to
exactly `100.0` whenever total spending is non-zero, via largest remainder (research R5).

### `MonthlyTotals` — `domain/models.py`

Frozen. The headline figures (FR-019, FR-020).

| Field | Type | Rules |
|-------|------|-------|
| `income` | `Money` | Sum of all credits; zero if none |
| `expenses` | `Money` | Sum of all debits; zero if none |
| `net` | `Money` | `income - expenses`; may be negative |
| `transaction_count` | `int` | Count of transactions in the request |

**Invariants** (asserted by test, per SC-002 and SC-009):
- `net == income - expenses`, exactly.
- Sum of every `CategoryTotal.total` equals `expenses`, exactly.
- `transaction_count` equals the number of transactions submitted — never fewer, including
  transactions dated outside the requested month (FR-006, SC-009).

### `SummaryInsight` — `domain/models.py`

Frozen. **The complete and only input a generator receives** (FR-026).

| Field | Type | Notes |
|-------|------|-------|
| `month` | `YearMonth` | The requested label |
| `currency` | `Currency` | |
| `totals` | `MonthlyTotals` | |
| `categories` | `tuple[CategoryTotal, ...]` | Ordered, immutable |
| `transactions` | `tuple[ValidatedTransaction, ...]` | Available for richer future generation |

A generator holding this has everything it needs and no route to anything else — no database handle,
no request object, no response builder.

### `YearMonth` — `domain/models.py`

Frozen year + month pair, parsed from `YYYY-MM`. Purely a label on the response (FR-006).

---

## Generator types (`generators/base.py`)

### `SavingSuggestion`

| Field | Type | Rules |
|-------|------|-------|
| `category` | `Category \| None` | Must be a category present in the input when spending exists; `None` only when there are no expenses (FR-022, US3 scenario 4) |
| `message` | `str` | Always non-empty, plain English |
| `estimated_monthly_saving` | `Money \| None` | `None` when no category is targeted |

### `GeneratedNarrative`

| Field | Type | Rules |
|-------|------|-------|
| `narrative` | `str` | Non-empty, plain English, no jargon (FR-021) |
| `suggestion` | `SavingSuggestion` | Exactly one, never a list, never absent (FR-022) |

### `SummaryGenerator` (Protocol)

One method: takes a `SummaryInsight`, returns a `GeneratedNarrative`. Structural typing so an external
LLM implementation needs no import from this package (research R6).

---

## Error types (`api/errors.py`)

### `ValidationViolation`

| Field | Type | Notes |
|-------|------|-------|
| `index` | `int \| None` | Zero-based position in the submitted list; `None` for request-level problems such as a malformed `month` (FR-013) |
| `field` | `str` | The field at fault |
| `code` | `str` | Stable machine-readable code — see the codes table in `contracts/openapi.yaml` |
| `message` | `str` | Human-readable, actionable without reading source (FR-013) |

**Rules**: violations accumulate across all transactions and all rules — no short-circuiting
(FR-012, SC-004). Ordering is by `index`, then by field name, so repeated identical requests produce
identical error output.

### `ErrorEnvelope`

Identical structure for every rejection the endpoint can produce (FR-015): a `code`, a `message`, the
`correlation_id`, and a `details` list of violations (empty for non-validation errors, never absent).

---

## Requirements traceability

| Requirement | Where it lives |
|-------------|----------------|
| FR-003, FR-007, FR-007a/b | `ValidatedTransaction`, `Direction`, `Category.kind` |
| FR-005, FR-005a/b/c | `Category` |
| FR-022 grounding, R12 | `Category.discretionary` |
| FR-006, FR-006a | `YearMonth` as label only; no date filter anywhere in `aggregation.py` |
| FR-008, FR-024 | `Money`, `Currency` |
| FR-011..FR-015 | `ValidationViolation`, `ErrorEnvelope`, rule registry |
| FR-016..FR-020 | `CategoryTotal`, `MonthlyTotals` |
| FR-021, FR-022 | `GeneratedNarrative`, `SavingSuggestion` |
| FR-023 | Response models — all fields always present |
| FR-025, FR-026, FR-028 | `SummaryGenerator`, `SummaryInsight`, frozen aggregates |
| SC-002, SC-009 | `MonthlyTotals` invariants |
