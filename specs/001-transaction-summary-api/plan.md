# Implementation Plan: Transaction Summary API

**Branch**: `001-transaction-summary-api` | **Date**: 2026-08-30 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-transaction-summary-api/spec.md`

## Summary

A stateless HTTP endpoint that accepts a month label plus a caller-supplied list of transactions and
returns a fixed-shape JSON summary: category spending breakdown, headline income/expense/net totals, a
plain-English narrative, and exactly one saving suggestion.

The technical approach has three separable layers, and the separation is the design:

1. **Validation** — a lenient parse followed by an explicit rule-based pass that collects *every*
   violation in one sweep, including cross-field ones. This is deliberately not idiomatic framework
   validation, because the framework's short-circuiting would let a second defect hide behind a first
   (see Complexity Tracking).
2. **Aggregation** — pure Decimal arithmetic producing totals and category shares. No generator can
   reach these numbers, which is what makes FR-028 enforceable rather than aspirational.
3. **Generation** — the narrative and suggestion come from a `SummaryGenerator` chosen at startup from
   a registry. The default is deterministic and string-composing; an LLM implementation drops into the
   same seam later with no contract change, because the generator receives only already-computed
   aggregates and never touches the response envelope.

The endpoint performs no writes and stores nothing. That fact shapes the Constitution Check
substantially and is justified there rather than assumed.

## Technical Context

**Language/Version**: Python 3.11 (matches the existing `.venv`; `Decimal`, `StrEnum` and
`typing.Protocol` all available)

**Primary Dependencies**: FastAPI (routing, OpenAPI generation, dependency-injection seam for auth),
Pydantic v2 (JSON boundary parsing and response serialisation), uvicorn (ASGI server), structlog
(structured logging with contextvar-bound correlation IDs). All pinned to exact versions per
constitution.

**Storage**: N/A — the feature is stateless by specification (FR-004, FR-029). No database, no cache,
no filesystem writes. Transaction data lives only in request scope.

**Testing**: pytest, with `httpx`/`TestClient` for API-level tests. `pytest.mark.parametrize` over the
generator registry for the cross-generator contract suite. Coverage enforced on the domain layer.

**Target Platform**: Linux container behind the platform's TLS-terminating gateway.

**Project Type**: Single-project web service (library-shaped domain core + thin HTTP adapter).

**Performance Goals**: p95 under 1 second for requests up to 500 transactions (SC-005). Aggregation is
O(n) over transactions with no I/O, so the realistic budget is dominated by JSON parse and serialise.

**Constraints**: No binary floating point for money anywhere (constitution III). Response field set
identical for every successful request (FR-023). Default generator byte-identical across runs
(FR-027, SC-007). No transaction description, amount, or customer identifier in any log line
(FR-030, SC-008). Maximum 10,000 transactions per request (FR-009).

**Scale/Scope**: One endpoint, three supporting endpoints (`/health`, `/ready`, `/v1/categories`).
Roughly 14 source modules and three test tiers. No horizontal-scale concerns — the service is pure
compute and scales by replica count.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Initial evaluation (pre-research): PASS**
**Post-design re-evaluation (after Phase 1): PASS — see notes at the end of this section**

### I. Spec-Driven Delivery — PASS

`spec.md` is complete with zero `[NEEDS CLARIFICATION]` markers; all three were resolved by the user
before planning began. Every design decision below traces to a numbered requirement. Where this plan
makes a choice the spec left open, it is recorded in `research.md` with its rationale rather than
decided silently in code.

### II. Test-First (NON-NEGOTIABLE) — PASS

The task breakdown must order every test before its implementation. Three tiers are planned:

- **Unit** — money arithmetic, each validation rule in isolation, aggregation, share rounding, the
  deterministic generator.
- **Contract** — request/response schema conformance, error envelope shape, and a generator contract
  suite parameterised over every registered generator (this is what makes FR-025 verifiable rather
  than a claim).
- **Integration** — end-to-end through the HTTP boundary, including the full validation-failure path.

Each acceptance scenario in the spec maps to at least one named test. No test may be written after
the code it covers.

### III. Correctness & Idempotency of Money Movement (NON-NEGOTIABLE) — PASS, partly by non-application

This principle governs operations that "create, modify, or settle a financial position". This endpoint
does none of those: it performs no writes, holds no ledger, and returns a computed view of data the
caller already possesses. The sub-clauses therefore apply as follows, and the reasoning is recorded
here because a reviewer is entitled to challenge any claim of non-application.

| Sub-clause | Status | Justification |
|-----------|--------|---------------|
| Idempotency keys | **Not applicable** | No mutating effect exists to deduplicate. Replay safety is instead guaranteed structurally: FR-027 requires the default generator to be deterministic, so an identical request yields an identical response. SC-007 tests this over 100 consecutive runs. Adding an idempotency key would be ceremony protecting nothing. |
| Atomicity | **Satisfied in spirit** | There is no partial state to leave behind, but the analogous risk — a partially-validated request producing figures from a mix of good and bad data — is closed by FR-011: any invalid transaction rejects the whole request before any arithmetic runs. |
| Exact arithmetic | **Enforced** | `decimal.Decimal` throughout the domain. Money crosses the JSON boundary as a **string**, never a JSON number, so no consumer can round-trip it through a float. Currency is explicit on every response. A lint rule and a unit test both forbid `float` in the domain package. |
| Double-entry integrity | **Not applicable** | This is not a ledger; nothing is posted. The nearest invariant that *is* meaningful — that totals reconcile exactly against the input — is pinned by SC-002 and enforced by a property-style test asserting `income - expenses == net` and that category totals sum to total expenses. |
| Immutability | **Enforced where it exists** | No stored entries to preserve. All domain models are frozen; validated transactions and computed aggregates cannot be mutated after construction, so a generator cannot alter a figure it was handed. |

### IV. Auditability & Observability — PASS

No state-changing operation occurs, so the immutable-audit-record requirement has no subject. The
remaining obligations are met directly:

- Correlation ID middleware accepts an inbound `X-Correlation-Id` or mints one, binds it to a
  contextvar, echoes it on every response including errors, and stamps it on every log line.
- structlog emits JSON. A redaction processor is applied at the logger level, not at call sites, so
  omitting PII is the default rather than a thing each developer must remember (FR-030).
- `/health` and `/ready` endpoints, plus request count, error count, and latency metrics.

### V. Security & Data Protection — PASS, with one tracked dependency

- Authentication is enforced by a required FastAPI dependency on the summary route; the route cannot
  be reached unauthenticated. **Tracked dependency**: the platform's actual token-verification
  mechanism does not exist yet in this repository, so v1 ships a verifier seam with a deny-by-default
  implementation. It refuses all requests until a real verifier is injected — failing closed rather
  than open. See `research.md` R9.
- Server-side authorisation on every request; no gateway-only trust.
- No secrets in the repository; configuration via environment.
- Nothing is persisted, so encryption-at-rest has no subject. Data in transit is TLS-terminated at the
  platform gateway.
- All input validated at the boundary before use — this is the feature's central concern, not an
  afterthought.
- Dependencies pinned to exact versions and scanned in CI.

### Post-design re-evaluation

Phase 1 introduced no new constitutional concerns. The two design choices worth re-checking:

- **The custom validator** (Complexity Tracking below) *strengthens* Principle III compliance rather
  than weakening it — it exists precisely so that bad money data cannot slip through partially
  reported.
- **The generator seam** raises a legitimate question: could a future LLM generator violate Principle
  III by inventing figures? FR-028 and the design answer it — the generator returns only prose and a
  category reference; every monetary value in the response is assembled by the aggregation layer,
  which the generator cannot write to. The cross-generator contract test asserts that response figures
  are byte-identical across generators for the same input. An LLM can therefore write a misleading
  sentence, but it cannot produce a wrong number.

## Project Structure

### Documentation (this feature)

```text
specs/001-transaction-summary-api/
├── plan.md              # This file (/speckit-plan command output)
├── spec.md              # Feature specification
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── openapi.yaml
│   ├── summary-request.example.json
│   ├── summary-response.example.json
│   └── validation-error.example.json
├── checklists/
│   └── requirements.md  # Spec quality checklist (/speckit-specify output)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/transaction_summary/
├── __init__.py
├── config.py                   # Settings: generator choice, transaction cap, log level
├── api/
│   ├── app.py                  # FastAPI application factory, middleware, exception handlers
│   ├── routes.py               # POST /v1/summaries/monthly, GET /v1/categories, /health, /ready
│   ├── dependencies.py         # Authentication dependency, correlation-ID accessor
│   └── errors.py               # Error envelope model and handler registration
├── domain/
│   ├── money.py                # Money type over Decimal, currency + minor-unit rules
│   ├── categories.py           # Closed vocabulary, expense/income partition (FR-005)
│   ├── models.py               # Frozen ValidatedTransaction, CategoryTotal, MonthlyTotals, SummaryInsight
│   ├── validation.py           # Rule registry + accumulating runner (FR-011, FR-012)
│   ├── rules.py                # Individual validation rules, each independently testable (FR-013, FR-014)
│   └── aggregation.py          # Totals, category breakdown, largest-remainder shares (FR-016..FR-020)
├── generators/
│   ├── base.py                 # SummaryGenerator Protocol, GeneratedNarrative, SavingSuggestion
│   ├── deterministic.py        # Default generator: composes prose from aggregates (FR-027)
│   └── registry.py             # Name -> generator factory; selection from config (FR-025)
├── schemas/
│   ├── requests.py             # Lenient boundary models (permissive types, no business rules)
│   └── responses.py            # Fixed-shape response models (FR-023)
└── observability/
    └── logging.py              # structlog config, redaction processor, correlation binding

tests/
├── conftest.py                 # Shared fixtures, authenticated test client, generator parametrisation
├── support/
│   └── null_generator.py           # Second generator implementation, test-only (research R7)
├── contract/
│   ├── test_summary_contract.py    # Response shape stable across all inputs
│   ├── test_error_contract.py      # Error envelope identical for every rejection (FR-015)
│   └── test_generator_contract.py  # Parameterised over every registered generator (FR-025)
├── integration/
│   ├── test_summary_endpoint.py    # Happy paths, US1 + US3 acceptance scenarios
│   ├── test_validation_endpoint.py # US2 acceptance scenarios, multi-defect aggregation
│   └── test_observability.py       # Correlation ID propagation, log redaction (SC-008)
├── performance/
│   └── test_latency.py             # SC-005 p95 latency budget
└── unit/
    ├── test_money.py
    ├── test_categories.py
    ├── test_validation_rules.py    # One test class per rule
    ├── test_aggregation.py         # Includes share-rounding and reconciliation invariants
    └── test_deterministic_generator.py
```

**Structure Decision**: Single project, with the domain core deliberately isolated from the HTTP
adapter. `domain/` and `generators/` import nothing from `api/` or `schemas/`, which is what allows
the aggregation logic to be unit-tested without a web framework and lets a future LLM generator be
developed against the domain types alone. The dependency direction is enforced by an import-linter
rule in CI rather than by convention — the constitution's swappability requirement (FR-025) is only
credible if the boundary is mechanically checked.

## Complexity Tracking

> **No constitution violations were identified.** The row below records a deliberate departure from
> the simplest available implementation, documented here so a reviewer can challenge it rather than
> discover it.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Hand-written validation pass over a lenient parse, instead of idiomatic Pydantic field/model validators | FR-012 and SC-004 require *every* defect in a request to be reported in one response, with no second rejection for a problem that was present but unreported the first time. Pydantic v2 short-circuits: a `model_validator(mode="after")` never runs if any field validator on that model failed, so a transaction with both a bad amount and a direction/category mismatch would report only the amount error, and the caller would be rejected twice for defects that existed simultaneously. | Pure Pydantic validation is less code and idiomatic, but it cannot satisfy SC-004 for transactions carrying more than one defect. The cost is one extra module (`domain/validation.py`) and permissive boundary models; the benefit is that each rule becomes independently unit-testable, which Principle II wants anyway. Pydantic is still used for everything it is good at — JSON shape, types, and response serialisation. |
