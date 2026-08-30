---

description: "Task list for Transaction Summary API implementation"
---

# Tasks: Transaction Summary API

**Input**: Design documents from `/specs/001-transaction-summary-api/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are **mandatory** for this feature, not optional. Constitution Principle II
(Test-First) is marked NON-NEGOTIABLE: tests are written first, observed to fail, and only then is the
implementation written. Every phase below orders tests before the code they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested, and
demonstrated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Single project. Source at `src/transaction_summary/`, tests at `tests/`, per plan.md.

---

## Two things to read before starting

**1. The response contract grows across phases, and that is intentional.** FR-023 promises a fixed
field set, but it promises it of the *finished* feature. US1 ships a response carrying `month`,
`currency`, `totals`, `categories`, and `meta`; US3 adds `narrative` and `suggestion`. Each addition is
purely additive and happens before the contract is published, so no consumer ever sees a field
disappear. `contracts/openapi.yaml` describes the end state and is asserted against in Polish (T078),
not after US1.

**2. Validation is built twice, deliberately.** Foundational (T021) ships a fail-fast converter that
raises on the first bad value — just enough for US1's happy path to run. US2 replaces it entirely
(T053) with the collecting rule registry. This is not wasted work masquerading as a plan: US2's value
is not that bad input is *rejected*, it is that every defect is reported *at once and clearly* (SC-004).
Splitting it this way keeps US1 shippable without pulling the whole validation subsystem forward.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and tooling

- [X] T001 Rename `requiements.txt` to `requirements.txt` at repository root and pin exact versions for fastapi, pydantic, uvicorn, structlog, pytest, httpx, ruff, mypy, import-linter (constitution requires pinned dependencies)
- [X] T002 Create the package tree from plan.md: `src/transaction_summary/{api,domain,generators,schemas,observability}/__init__.py` and `tests/{unit,contract,integration,support}/__init__.py`
- [X] T003 [P] Configure project metadata, ruff, and strict mypy settings in `pyproject.toml` (type hints required on all public functions per constitution)
- [X] T004 [P] Configure pytest paths, markers, and strict mode in `pyproject.toml`
- [X] T005 [P] Add an import-linter contract to `pyproject.toml` forbidding `domain` and `generators` from importing `api` or `schemas` — FR-025's swappability claim is only credible if the boundary is machine-checked
- [X] T006 [P] Add `.github/workflows/ci.yml` running ruff, mypy, import-linter, pytest, and a `pip-audit` dependency vulnerability scan (constitution Principle V: a known-exploitable dependency blocks release)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain primitives, the HTTP shell, auth, and observability. Everything here is shared by
all three stories.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational (write first, watch them fail)

- [X] T007 Create `tests/conftest.py` with an authenticated `TestClient` fixture that explicitly overrides the auth dependency, plus shared Decimal comparison helpers
- [X] T008 [P] Unit tests for `Money` and `Currency` in `tests/unit/test_money.py`: canonical string formatting, minor-unit enforcement per currency (JPY=0, GBP=2, KWD=3), cross-currency arithmetic raising
- [X] T009 [P] Unit tests for the category vocabulary in `tests/unit/test_categories.py`: exhaustive membership, expense/income partition, `discretionary` flag correctness
- [X] T010 [P] Unit test in `tests/unit/test_no_float_in_domain.py` asserting no `float` appears anywhere in `src/transaction_summary/domain/` (constitution Principle III)
- [X] T011 [P] Unit tests for `Direction` and `YearMonth` in `tests/unit/test_domain_primitives.py`, including `YYYY-MM` parse and rejection of `2026-13`
- [X] T012 [P] Integration test in `tests/integration/test_auth.py` asserting the summary route returns 401 with **no** verifier configured — the deny-by-default behaviour from research R9 is a security guarantee and must be pinned by a test, not left to configuration
- [X] T013 [P] Integration test for `/health` and `/ready` in `tests/integration/test_probes.py`, including `/ready` returning 503 when no verifier is configured
- [X] T014 [P] Integration test in `tests/integration/test_observability.py` for correlation-ID echo, generation when absent, and presence on every log line
- [X] T015 [P] Contract test for `GET /v1/categories` in `tests/contract/test_categories_contract.py` against the schema in `contracts/openapi.yaml`

### Implementation for Foundational

- [X] T016 [P] Implement `Currency` with the curated ISO 4217 minor-unit map in `src/transaction_summary/domain/money.py` (research R8)
- [X] T017 Implement frozen `Money` over `decimal.Decimal` in `src/transaction_summary/domain/money.py` with canonical minor-unit string formatting (depends on T016)
- [X] T018 [P] Implement the `Category` StrEnum with `kind` and `discretionary` attributes in `src/transaction_summary/domain/categories.py` (FR-005a, research R12)
- [X] T019 [P] Implement `Direction` and `YearMonth` in `src/transaction_summary/domain/models.py`
- [X] T020 Implement frozen `ValidatedTransaction` in `src/transaction_summary/domain/models.py`, constructible only from validated input (depends on T017, T018, T019)
- [X] T021 Implement an interim fail-fast raw→`ValidatedTransaction` converter in `src/transaction_summary/domain/validation.py` — raises on the first bad value; **replaced wholesale by T053 in US2**
- [X] T022 [P] Implement permissive boundary models `RawSummaryRequest` and `RawTransaction` in `src/transaction_summary/schemas/requests.py` (shape only, no business rules — research R3)
- [X] T023 [P] Implement `Settings` in `src/transaction_summary/config.py` for generator name, transaction cap, auth verifier, and log level
- [X] T024 [P] Implement structlog JSON configuration and the **redaction processor** in `src/transaction_summary/observability/logging.py`, denylisting `description`, `amount`, `transactions`, and customer identifiers at the processor level so leaking requires deliberate effort (research R10)
- [X] T025 Implement correlation-ID middleware binding to a contextvar in `src/transaction_summary/api/app.py`
- [X] T026 Implement the auth dependency in `src/transaction_summary/api/dependencies.py` with a verifier `Protocol`, a **deny-all default**, and a `dev-static` verifier selectable only by explicit configuration
- [X] T027 Implement the FastAPI application factory in `src/transaction_summary/api/app.py` wiring middleware, logging, and exception handling (depends on T024, T025, T026)
- [X] T028 Implement `/health` and `/ready` in `src/transaction_summary/api/routes.py`, with `/ready` reporting not-ready when no verifier is configured
- [X] T029 Implement `GET /v1/categories` in `src/transaction_summary/api/routes.py` publishing the vocabulary (FR-005b)

**Checkpoint**: The service starts, refuses unauthenticated traffic, logs safely, and publishes its
category vocabulary. User story work can begin.

---

## Phase 3: User Story 1 - See where my money went last month (Priority: P1) 🎯 MVP

**Goal**: Submit a month and transactions, receive correct category totals plus income, expense, net,
and transaction count.

**Independent Test**: POST a month with income and expenses across several categories; verify every
category total, the headline figures, descending order, and that shares sum to exactly 100.0.

### Tests for User Story 1 (write first, watch them fail) ⚠️

- [X] T030 [P] [US1] Unit tests for income/expense/net totals in `tests/unit/test_aggregation.py`, including income-only, expense-only, and empty inputs
- [X] T031 [P] [US1] Unit tests for category breakdown in `tests/unit/test_aggregation_breakdown.py`: same-category merging, descending order, and tie-break by category key so ordering never depends on dict iteration
- [X] T032 [P] [US1] Unit tests for largest-remainder share allocation in `tests/unit/test_shares.py` asserting shares sum to exactly `100.0` across many randomised splits (research R5)
- [X] T033 [P] [US1] Unit tests for reconciliation invariants in `tests/unit/test_reconciliation.py`: `net == income - expenses` exactly, and category totals summing exactly to expenses (SC-002)
- [X] T034 [P] [US1] Contract test in `tests/contract/test_summary_contract.py` asserting the response shape, and that every monetary value is a JSON **string** rather than a number (constitution Principle III)
- [X] T035 [P] [US1] Integration test in `tests/integration/test_summary_endpoint.py` covering US1 acceptance scenarios 1–5, including the empty-month case returning a zeroed summary rather than an error
- [X] T036 [P] [US1] Integration test in `tests/integration/test_month_is_label.py` asserting out-of-month transactions are included, `transaction_count` equals the submitted count, and no warning is emitted (FR-006, US1 scenario 6, SC-009)

### Implementation for User Story 1

- [X] T037 [P] [US1] Implement frozen `CategoryTotal` and `MonthlyTotals` in `src/transaction_summary/domain/models.py`
- [X] T038 [US1] Implement `compute_totals` in `src/transaction_summary/domain/aggregation.py` summing by `Direction` with no date filtering of any kind (FR-006a)
- [X] T039 [US1] Implement `compute_category_breakdown` in `src/transaction_summary/domain/aggregation.py`: expense categories only, ordered by total descending, ties broken by category key
- [X] T040 [US1] Implement largest-remainder share allocation in `src/transaction_summary/domain/aggregation.py` (depends on T039)
- [X] T041 [US1] Implement frozen `SummaryInsight` assembly in `src/transaction_summary/domain/aggregation.py` (depends on T038, T040)
- [X] T042 [P] [US1] Implement response models for `month`, `currency`, `totals`, `categories`, and `meta` in `src/transaction_summary/schemas/responses.py`, serialising every `Money` as a string
- [X] T043 [US1] Implement `POST /v1/summaries/monthly` in `src/transaction_summary/api/routes.py` wiring parse → interim convert → aggregate → respond (depends on T041, T042)

**Checkpoint**: US1 is fully functional and demonstrable. A banking app could render a complete monthly
breakdown screen from this alone.

---

## Phase 4: User Story 2 - Be told clearly when my data is wrong (Priority: P2)

**Goal**: Every defect in a request is reported together, each naming its transaction position, field,
and a reason an integrator can act on.

**Independent Test**: Submit a request with several distinct defects across different transactions —
including two defects on the *same* transaction — and verify all of them appear in one response.

### Tests for User Story 2 (write first, watch them fail) ⚠️

- [X] T044 [P] [US2] Unit tests for each request-level rule in `tests/unit/test_request_rules.py`: malformed month, unknown currency, transactions not a list. (Mixed currency, FR-008, is prevented structurally — the schema has a single request-level `currency` field and no per-transaction currency, so there is nowhere to express a second one; no runtime rule is needed.)
- [X] T045 [P] [US2] Unit tests for each transaction-level rule in `tests/unit/test_transaction_rules.py`: missing fields, unreal dates such as `2026-02-30`, non-numeric amounts, zero and negative amounts, over-precise amounts, empty and over-long descriptions, unknown categories, invalid direction values
- [X] T046 [P] [US2] Unit test in `tests/unit/test_violation_collection.py` asserting a transaction with **both** a negative amount and an unknown category reports **two** violations — this single test is what separates a correct implementation from a plausible one, since idiomatic framework validation short-circuits here (SC-004, plan Complexity Tracking)
- [X] T047 [P] [US2] Unit test in `tests/unit/test_violation_ordering.py` asserting violations sort deterministically by index then field, so identical requests yield identical error bodies
- [X] T048 [P] [US2] Contract test in `tests/contract/test_error_contract.py` asserting 401, 413, and 422 all return the identical envelope shape with `details` present-but-empty for non-validation errors (FR-015)
- [X] T049 [P] [US2] Integration test in `tests/integration/test_validation_endpoint.py` covering US2 acceptance scenarios 1–7 and reproducing `contracts/validation-error.example.json`, including whole-request rejection when any single transaction is invalid
- [X] T050 [P] [US2] Integration test in `tests/integration/test_transaction_cap.py` asserting a request over 10,000 transactions returns 413 citing the limit and the submitted count, and that the check runs *before* per-transaction work (research R11)
- [X] T051 [P] [US2] Integration test in `tests/integration/test_no_second_rejection.py` implementing SC-004 directly: submit a multi-defect request, programmatically correct every reported violation, resubmit, and assert the retry succeeds

### Implementation for User Story 2

- [X] T052 [P] [US2] Implement `ValidationViolation` and `ErrorEnvelope` models in `src/transaction_summary/api/errors.py` with the stable code vocabulary listed in `contracts/openapi.yaml`
- [X] T053 [US2] Implement the rule registry and accumulating runner in `src/transaction_summary/domain/validation.py`, **replacing** the interim converter from T021 — runs every rule against every transaction and collects all results without short-circuiting (FR-011, FR-012)
- [X] T054 [P] [US2] Implement request-level rules in `src/transaction_summary/domain/rules.py`: month format, currency recognition, transactions list shape
- [X] T055 [US2] Implement transaction field rules in `src/transaction_summary/domain/rules.py`: presence, real calendar date, numeric amount, strictly positive amount, minor-unit precision, description non-empty and length-capped
- [X] T056 [US2] Implement category membership and direction value rules in `src/transaction_summary/domain/rules.py`, with the unknown-category message naming the offending value
- [X] T057 [US2] Implement the direction/category consistency rule in `src/transaction_summary/domain/rules.py` — this rule must run even when other rules on the same transaction have already failed, which is precisely why validation is hand-rolled (FR-007b)
- [X] T058 [US2] Implement the transaction-count pre-check in `src/transaction_summary/domain/validation.py` ahead of per-item rules so oversized requests are rejected cheaply
- [X] T059 [US2] Implement deterministic violation ordering in `src/transaction_summary/domain/validation.py`
- [X] T060 [US2] Register exception handlers mapping validation, cap, and auth failures onto 422, 413, and 401 in `src/transaction_summary/api/errors.py` and wire them in `src/transaction_summary/api/app.py`

**Checkpoint**: US1 and US2 both work. Bad data is rejected with errors an integrator can act on in one
pass.

---

## Phase 5: User Story 3 - Plain-English summary and one thing to act on (Priority: P3)

**Goal**: A narrative paragraph grounded in the customer's real figures, plus exactly one actionable
saving suggestion — produced by a generator that can later be swapped for an LLM with no contract
change.

**Independent Test**: Submit a realistic month; verify the narrative quotes real figures in jargon-free
English and the suggestion targets a category the customer actually spent in. Then swap the generator
and verify every figure is byte-identical.

### Tests for User Story 3 (write first, watch them fail) ⚠️

- [X] T061 [P] [US3] Unit tests in `tests/unit/test_deterministic_generator.py` asserting the narrative states the real total, names the largest category, and contains none of a jargon denylist (FR-021, US3 scenario 1)
- [X] T062 [P] [US3] Unit test in `tests/unit/test_deterministic_generator_overspend.py` asserting the narrative plainly states overspending when expenses exceed income (US3 scenario 2)
- [X] T063 [P] [US3] Unit test in `tests/unit/test_deterministic_generator_empty.py` asserting a sensible narrative and suggestion when there are no expenses, with `category` and `estimated_monthly_saving` null rather than fields omitted (US3 scenario 4, FR-023)
- [X] T064 [P] [US3] Unit test in `tests/unit/test_suggestion_selection.py` asserting the suggestion targets the largest **discretionary** category — using the `contracts/` example where housing is 71.3% of spending, the expected target is `dining`, because telling someone to spend less on rent is grounded in their data and useless to them (research R12)
- [X] T065 [P] [US3] Determinism test in `tests/unit/test_determinism.py` asserting 100 consecutive runs of the default generator produce byte-identical output (FR-027, SC-007)
- [X] T066 [P] [US3] Cross-generator contract test in `tests/contract/test_generator_contract.py`, parameterised over every registered generator, asserting only the universal invariants: narrative non-empty, exactly one suggestion, suggestion category present in the input. Determinism is deliberately **not** asserted here — a sampling LLM would fail it legitimately, and a suite that blocks the swap it exists to enable is worse than no suite (research R7)
- [X] T067 [P] [US3] Integration test in `tests/integration/test_generator_swap.py` asserting that swapping generators changes only `narrative`, `suggestion.message`, and `meta.generator`, while every monetary figure and share is byte-identical (FR-028, US3 scenario 5)

### Implementation for User Story 3

- [X] T068 [P] [US3] Implement the `SummaryGenerator` Protocol plus frozen `GeneratedNarrative` and `SavingSuggestion` in `src/transaction_summary/generators/base.py`, taking `SummaryInsight` and returning prose only — no path exists for a generator to write a figure (FR-026, FR-028)
- [X] T069 [US3] Implement deterministic narrative composition in `src/transaction_summary/generators/deterministic.py` from aggregates only, with no randomness and no time-dependent input
- [X] T070 [US3] Implement suggestion selection in `src/transaction_summary/generators/deterministic.py` using the `discretionary` flag, with a 25% estimate rounded to minor units and documented fallbacks for no-discretionary-spend and no-spend months
- [X] T071 [P] [US3] Implement the name-keyed generator registry and config-driven selection in `src/transaction_summary/generators/registry.py` (FR-025)
- [X] T072 [P] [US3] Implement a `NullGenerator` test double in `tests/support/null_generator.py`, registered for tests only — without a second implementation the parameterised suite in T066 passes vacuously and proves nothing about swappability (research R7)
- [X] T073 [US3] Extend `src/transaction_summary/schemas/responses.py` with the `narrative` and `suggestion` fields, always present, completing the published contract
- [X] T074 [US3] Wire the configured generator into `POST /v1/summaries/monthly` in `src/transaction_summary/api/routes.py`, assembling figures from aggregation and prose from the generator (depends on T071, T073)
- [X] T075 [US3] Populate `meta.generator` and `meta.schema_version` in `src/transaction_summary/schemas/responses.py` for observability

**Checkpoint**: All three user stories are independently functional and the LLM swap is rehearsed and
tested.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Verification of whole-system properties that no single story owns

- [X] T076 [P] Suite-wide log redaction assertion in `tests/integration/test_log_redaction_suite.py`: run every scenario and assert no transaction description, amount, or customer identifier appears in captured logs (SC-008)
- [X] T077 [P] Performance test in `tests/performance/test_latency.py` asserting p95 under one second for 500 transactions (SC-005)
- [X] T078 [P] Test in `tests/contract/test_openapi_matches_contract.py` asserting the FastAPI-generated OpenAPI document matches `specs/001-transaction-summary-api/contracts/openapi.yaml`, so the published contract cannot drift from the code
- [X] T079 [P] Test in `tests/contract/test_money_is_string.py` asserting every monetary field in every response across the suite serialises as a JSON string, never a number (constitution Principle III)
- [X] T080 [P] Configure a coverage gate over `src/transaction_summary/domain/` in `pyproject.toml`
- [X] T081 [P] Write `README.md` covering setup, running, and — prominently — that `month` is a label and never a filter, making transaction-list scoping the caller's responsibility (FR-006a; this documentation is a spec-level obligation, not a nicety)
- [X] T082 [P] Write `docs/generators.md` explaining how to add a generator and what the contract test suite will demand of it
- [X] T083 Delete the interim converter remnants from T021 and confirm import-linter still passes with no `api`/`schemas` imports inside `domain` or `generators`
- [X] T084 Run all seven `quickstart.md` scenarios end to end and record actual against expected outcomes
- [X] T085 Review the implementation against `.specify/memory/constitution.md`, confirming each Principle III sub-clause verdict in plan.md still holds — and record the outstanding **deployment blocker**: no real token verifier exists, so the service must not be deployed until one is injected (research R9)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3–5)**: All depend on Foundational
  - US1 is independent once Foundational completes
  - US2 replaces T021 with T053; it can be developed in parallel with US1 but the swap lands cleanest after US1's endpoint exists
  - US3 depends on `SummaryInsight` (T041) from US1 — the generator has nothing to narrate without aggregates
- **Polish (Phase 6)**: Depends on all three stories

### User Story Dependencies

- **US1 (P1)**: No dependencies on other stories. Fully independent.
- **US2 (P2)**: No dependency on US1's *aggregation*; shares only the endpoint. Independently testable
  because a validation failure returns before aggregation ever runs.
- **US3 (P3)**: Requires T041 (`SummaryInsight`) from US1. This is the one genuine cross-story
  dependency and it is unavoidable — a narrative about figures needs the figures.

### Within Each User Story

- Tests are written and observed to FAIL before implementation (Principle II, non-negotiable)
- Domain models → aggregation/rules → schemas → routes
- Story complete and demonstrable before moving to the next priority

### Parallel Opportunities

- T003–T006 in Setup run in parallel
- T008–T015 (all Foundational tests) run in parallel after T007
- T016, T018, T019, T022, T023, T024 run in parallel
- T030–T036 (all US1 tests) run in parallel
- T044–T051 (all US2 tests) run in parallel
- T061–T067 (all US3 tests) run in parallel
- T076–T082 in Polish run in parallel
- With multiple developers: US1 and US2 proceed concurrently after Foundational; US3 starts once T041
  lands

---

## Parallel Example: User Story 1

```bash
# Write all US1 tests together first — every one should fail:
Task: "Unit tests for totals aggregation in tests/unit/test_aggregation.py"
Task: "Unit tests for category breakdown ordering in tests/unit/test_aggregation_breakdown.py"
Task: "Unit tests for largest-remainder shares in tests/unit/test_shares.py"
Task: "Unit tests for reconciliation invariants in tests/unit/test_reconciliation.py"
Task: "Contract test for response shape in tests/contract/test_summary_contract.py"
Task: "Integration test for US1 scenarios 1-5 in tests/integration/test_summary_endpoint.py"
Task: "Integration test for out-of-month inclusion in tests/integration/test_month_is_label.py"

# Then the parallelisable implementation tasks:
Task: "CategoryTotal and MonthlyTotals models in src/transaction_summary/domain/models.py"
Task: "Response models in src/transaction_summary/schemas/responses.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational — blocks everything
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart Scenarios 1, 3, and 4
5. Demo the monthly breakdown

At this point the service produces correct, reconcilable figures, refuses unauthenticated traffic, and
leaks nothing to logs. It rejects bad data bluntly rather than helpfully, and says nothing in English.

### Incremental Delivery

1. Setup + Foundational → the service starts and is safe
2. **+ US1** → correct figures. MVP, demonstrable.
3. **+ US2** → an integrator can adopt it without guessing. Quickstart Scenario 2 passes.
4. **+ US3** → the customer-facing narrative and suggestion, and the LLM swap is rehearsed. Quickstart
   Scenarios 5 and 6 pass.
5. **+ Polish** → whole-system guarantees verified.

### Parallel Team Strategy

1. Everyone on Setup + Foundational
2. Then: Developer A on US1, Developer B on US2 (T052/T054 need no US1 code), Developer C on
   observability polish until T041 lands, then US3

---

## Notes

- [P] = different files, no dependencies on incomplete work
- Verify every test fails before writing the code it covers — a test that passes on first write is
  testing nothing
- Commit after each task or logical group
- **T046 and T067 are the two tests worth writing carefully.** T046 is the only thing standing between
  a correct validator and a plausible one that silently short-circuits. T067 is the only proof that the
  LLM swap this feature was designed around will actually work.
- The `dev-static` auth verifier must never be configured in a deployed environment
