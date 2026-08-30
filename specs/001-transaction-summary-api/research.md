# Phase 0 Research: Transaction Summary API

**Date**: 2026-08-30 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Every `NEEDS CLARIFICATION` from the Technical Context is resolved below. Each entry records what was
chosen, why, and what was rejected — so a later reader can reopen a decision without re-deriving it.

---

## R1 — Web framework

**Decision**: FastAPI on uvicorn, with Pydantic v2 at the JSON boundary only.

**Rationale**: Three things this feature needs are things FastAPI gives directly. It generates the
OpenAPI document from the response models, so the published contract cannot silently drift from the
code — which matters because FR-023 promises a fixed field set and FR-025 promises that set survives a
generator swap. Its dependency-injection system provides a clean, testable seam for the authentication
requirement (R9) that is enforced at the route rather than remembered by each handler. And Pydantic v2
serialises `Decimal` to a JSON string without intermediate float conversion, which Principle III
requires.

**Alternatives considered**: *Flask* — would need OpenAPI, validation and DI bolted on separately.
*Django REST Framework* — brings an ORM and app scaffolding this stateless service has no use for.
*Plain ASGI* — full control, but re-implements request parsing and error handling that must be
correct on day one in a banking context.

---

## R2 — Representing money in JSON

**Decision**: `decimal.Decimal` throughout the domain. Money crosses the JSON boundary as a **string**
(`"1875.40"`), never as a JSON number. Currency is a sibling field, never embedded in the amount
string.

**Rationale**: Principle III forbids binary floating point for monetary values, and the ban is
worthless if it stops at the serialiser. JSON numbers are IEEE 754 doubles in most consumers —
JavaScript's `JSON.parse` included — so emitting `1875.40` as a number hands the caller a float no
matter what the server used internally. A string forces the consumer to make a deliberate choice.
Amounts are always formatted to the currency's minor-unit count (R8), so `"1875.4"` and `"1875.400"`
never appear; the representation is canonical, which SC-007's byte-identical requirement depends on.

**Alternatives considered**: *JSON numbers* — friendlier to casual consumers, but silently reintroduces
the exact failure Principle III names. *Integer minor units* (`187540`) — precise and unambiguous, but
every consumer must know each currency's exponent to display it, and a missed division is a 100x error
in a banking UI. *`{"amount": "1875.40", "currency": "GBP"}` per value* — verbose when repeated across
every category row; currency is stated once at response level instead, since FR-008 guarantees a
single currency per request.

---

## R3 — Reporting every validation error in one pass

**Decision**: Two-stage validation. Stage one is a permissive Pydantic parse that only checks JSON
shape (object, list, field presence as `str | None`-style loose types). Stage two is an explicit rule
registry in `domain/validation.py`, where each rule is an independent callable returning zero or more
violations; the validator runs **all** rules against **all** transactions and accumulates results.

**Rationale**: This is the plan's one piece of deliberate extra machinery, recorded in Complexity
Tracking, and it exists because the idiomatic approach cannot meet the requirement. Pydantic v2
short-circuits within a model: if a field validator fails, `model_validator(mode="after")` never runs.
A transaction with a negative amount *and* a direction/category mismatch would report only the
negative amount. The caller fixes it, resubmits, and is rejected a second time for a defect that was
present all along — exactly what SC-004 forbids. Splitting rules apart also gives each one a natural
unit test, which Principle II wants regardless.

**Alternatives considered**: *Pure Pydantic validators* — rejected above. *`model_validator(mode="before")`
doing everything* — recovers completeness but collapses all rules into one opaque function that is hard
to test rule-by-rule and hard to extend. *Two-pass Pydantic (parse, then re-validate)* — effectively the
chosen design, but expressed in a framework idiom that obscures what is happening.

**Consequence to watch**: boundary models are permissive, so the domain must never assume Pydantic has
enforced a business rule. The rule registry is the single source of truth for validity, and
`ValidatedTransaction` is constructible only through it.

---

## R4 — Category vocabulary

**Decision**: A `StrEnum`-backed closed vocabulary in `domain/categories.py`, partitioned into expense
and income categories, exposed to callers via `GET /v1/categories`.

**Rationale**: FR-005 fixes the closedness; this decision is about representation. A `StrEnum` gives
type-checked internal use, a stable wire value, and an automatically correct membership test for
validation. Publishing the vocabulary over an endpoint (FR-005b) lets integrators validate before
sending rather than discovering the list through rejections. The expense/income partition is data on
the enum member rather than a parallel set, so the direction/category consistency rule (FR-007b) reads
directly off the category and cannot drift out of sync.

**Alternatives considered**: *Free-form strings* — ruled out by the user's answer to Q1. *Database or
config-file taxonomy* — would make the vocabulary runtime-mutable, undermining FR-005c's versioning
guarantee and adding state to a deliberately stateless service. *Hierarchical categories* — real banking
taxonomies are hierarchical, but nothing in the spec asks for it and it would complicate both the
breakdown and the suggestion; deferred.

---

## R5 — Category shares that add up

**Decision**: Shares are computed to one decimal place using the **largest remainder method**, so the
published shares sum to exactly 100.0 whenever there is any spending.

**Rationale**: Naive per-category rounding produces breakdowns that sum to 99.9 or 100.1. In a banking
UI that renders a pie chart with labels, this is the kind of visible arithmetic failure that costs
customer trust disproportionately to its size. Largest remainder is deterministic given a deterministic
input order, which SC-007 needs. Ties in the remainder are broken by category key ascending so the
result cannot depend on dict ordering.

**Alternatives considered**: *Round-half-even per category, accept the drift* — simplest, but ships a
visible defect. *Return unrounded ratios and let the client round* — pushes the same problem to every
consumer, and different clients would disagree. *Two decimal places* — reduces but does not eliminate
the drift, and is more precision than a spending breakdown warrants.

---

## R6 — Generator abstraction and selection

**Decision**: A `SummaryGenerator` `Protocol` in `generators/base.py` with a single method taking a
`SummaryInsight` and returning a `GeneratedNarrative`. Implementations register in a name-keyed
registry; `config.py` selects one by name at startup. Default: `deterministic`.

**Rationale**: `Protocol` rather than an ABC means a future LLM generator — likely developed in a
separate module or package — satisfies the interface structurally without importing this codebase's
base class. The registry keeps selection to a configuration value rather than a code change, which is
what FR-025's "selectable at configuration time" asks for. The critical design point is the argument
type: `SummaryInsight` carries the already-computed aggregates and the validated transactions and
nothing else (FR-026), so a generator has no access to a data source, no ability to re-derive figures,
and no route into the response envelope. That containment is what makes the swap safe rather than
merely possible.

**Alternatives considered**: *ABC with inheritance* — couples external implementations to this package.
*Passing raw request data to the generator* — would let a generator compute its own figures that
disagree with the response's, precisely the failure FR-028 exists to prevent. *A callable type alias* —
loses the named method and makes the contract harder to document.

---

## R7 — Determinism and cross-generator contract testing

**Decision**: `tests/contract/test_generator_contract.py` is parameterised over every entry in the
registry via a `pytest` fixture. It asserts the invariants that must hold for *any* generator.
Determinism (FR-027) is asserted separately, against the default generator only.

**Rationale**: FR-025's promise is unfalsifiable without a test that actually runs more than one
implementation. Splitting the assertions matters: shape, presence, and grounding invariants
("suggestion references a category present in the input", "narrative is non-empty", "every monetary
figure in the response is unchanged from what aggregation produced") must hold universally, and an LLM
generator will satisfy them. Byte-identical repeat output must *not* be asserted universally, because a
sampling LLM will fail it legitimately — FR-027 scopes determinism to the default generator, and the
tests must scope it the same way or they will block the very swap they exist to enable.

A `NullGenerator` test double is registered in the test suite only, giving the parameterised suite a
second implementation from day one. Without it the suite would pass vacuously with a single generator
and prove nothing.

**Alternatives considered**: *Test only the default generator* — leaves FR-025 unverified until the day
someone tries the swap, which is the worst moment to discover an interface problem. *Assert determinism
for all generators* — would encode an assumption that contradicts the feature's own stated future.

---

## R8 — Currency and minor units

**Decision**: ISO 4217 alphabetic codes validated against a curated map of currency to minor-unit
exponent, defaulting to 2 for listed currencies only; unrecognised codes are rejected. Amounts with
more decimal places than the currency permits are a validation error, never silently rounded.

**Rationale**: FR-014 requires rejecting over-precise amounts, which is impossible without knowing each
currency's exponent. The exponent is not uniformly 2 — JPY and KRW are 0, BHD and KWD are 3 — so a
hardcoded 2 would wrongly reject a legitimate `1000` JPY expense written as `1000.00`, or wrongly
accept `1.234` KWD nowhere. Rejecting rather than rounding follows Principle III: silently changing a
customer's figure is exactly the drift the constitution forbids.

**Alternatives considered**: *Assume 2 decimal places for everything* — wrong for real currencies and
fails the first non-Western integration. *A full ISO 4217 library dependency* — more surface than a
single-purpose service needs; a curated map covering the currencies actually in scope is auditable at a
glance. *Accept any precision and round to the currency's minor units* — silently alters submitted
financial data.

---

## R9 — Authentication seam

**Decision**: A required FastAPI dependency guards the summary route. The token verifier behind it is
an injectable `Protocol` whose default implementation **denies every request**. A real verifier must be
supplied via configuration for the service to serve traffic; tests override it explicitly.

**Rationale**: The spec assumes "the platform's standard mechanism" (Assumptions), but no such
mechanism exists in this repository yet — this is the plan's one genuinely unresolved external
dependency, and it is recorded rather than papered over. The design decision that matters is the
failure direction: a default that allows requests through would let the service ship apparently working
and completely unauthenticated, which Principle V treats as a reportable class of defect. Deny-by-default
makes the missing piece impossible to ignore — the service refuses traffic until it is wired up.

**Alternatives considered**: *No auth in v1, add later* — ships an open endpoint accepting customer
financial data. *A permissive development default* — the failure mode is a configuration oversight
reaching production, which is how open endpoints usually happen. *A hardcoded shared secret* — a
credential in the repository, forbidden outright by Principle V.

**Tracked as an open dependency**: the real verifier implementation is out of this feature's scope and
must be supplied before deployment.

---

## R10 — Structured logging, correlation, and redaction

**Decision**: structlog with a JSON renderer. Correlation ID is bound to a `contextvar` by middleware
and injected into every event by a processor. A **redaction processor** sits in the processor chain and
drops or masks any key on a denylist (`description`, `amount`, `transactions`, `customer_id`, and
similar) before rendering.

**Rationale**: FR-030 and SC-008 forbid transaction descriptions, amounts, and customer identifiers
from appearing in logs, and SC-008 tests this across the whole suite. Enforcing that at each call site
means it holds only until someone adds a debug line under deadline pressure. Putting redaction in the
processor chain makes safety the default path and leaking the thing that requires deliberate effort.
Binding the correlation ID by contextvar rather than threading it through function signatures keeps the
domain layer free of logging concerns entirely.

**Alternatives considered**: *stdlib logging with a JSON formatter* — workable, but contextvar binding
and processor chains are extra scaffolding structlog already provides. *Redaction at call sites* —
relies on discipline for a requirement that has an automated test. *No logging of request payloads at
all* — nearly right, and effectively what redaction produces, but a denylist processor also protects
against payload fragments arriving via exception messages.

---

## R11 — Transaction cap and performance

**Decision**: Hard cap of 10,000 transactions per request, checked before any per-transaction work.
Rejection cites the limit and the submitted count.

**Rationale**: FR-009 requires a documented cap; the spec's Assumptions offer 10,000 as a working
default and nothing in the design argues against it. A month of retail-customer transactions is
typically under 200, so the cap is roughly two orders of magnitude of headroom while still bounding
worst-case memory and response time. Checking the count before validating individual transactions
means a caller who submits a million rows gets a fast, cheap rejection rather than a slow one.

Aggregation is a single O(n) pass with no I/O, so SC-005's one-second p95 at 500 transactions has
very wide margin; JSON parsing dominates the budget.

**Alternatives considered**: *No cap* — unbounded memory from a single request. *Pagination or
streaming* — meaningful only for inputs far beyond a month of personal transactions, and would
complicate the contract for no realistic benefit. *A lower cap such as 1,000* — risks rejecting
legitimate business-account months.

---

## R12 — How the deterministic generator chooses its suggestion

**Decision**: The suggestion targets the largest **discretionary** expense category, not simply the
largest expense category. Housing, utilities, health, groceries, and education are treated as
necessities and excluded from selection — they cover essential spending a customer has little
realistic room to cut, and the worked example bears this out: groceries (£179.85) is the largest
category after housing, and if it were eligible the suggestion would tell a customer to buy less
food, which is the same failure mode as suggesting they spend less on rent. The estimated saving is 25% of that category's total, rounded to the
currency's minor units. When there are no discretionary expenses, the suggestion falls back to the
largest expense category of any kind; when there are no expenses at all, `category` and
`estimated_monthly_saving` are `null` and the message is a plain acknowledgement (US3 scenario 4).

**Rationale**: FR-022 requires the suggestion to be grounded in the customer's own spending, and the
worked example in `contracts/` shows why "largest category" is the wrong reading of that. Housing is
71.3% of that customer's spending — a suggestion to spend less on rent is technically grounded in
their data and completely useless to them. Advice a customer cannot act on reads as the system not
understanding their life, which is a worse outcome than blander advice they can act on. Excluding
non-discretionary categories is a small rule that changes the suggestion from noise into something
a person could actually do this month.

The 25% figure is a deliberate placeholder: large enough to be worth mentioning, modest enough not to
read as a lecture. It is a single constant, easy to tune once real customer reaction exists, and the
`estimated_monthly_saving` field is explicitly labelled an estimate.

**Alternatives considered**: *Largest category outright* — produces "spend less on rent". *Category
with the most transactions* — targets frequency rather than money, and would often surface a cheap
habit while ignoring an expensive one. *Comparison against a peer benchmark or the customer's own
history* — more genuinely personalised, but requires stored history the service does not have (FR-004)
and would need care to avoid straying into regulated financial advice.

**Note for the future LLM generator**: the discretionary/non-discretionary split lives on the category
vocabulary, not inside the deterministic generator, so an LLM implementation inherits the same
grounding rather than rediscovering it.

---

## Resolved: no open `NEEDS CLARIFICATION` items

All Technical Context unknowns are resolved. One **external dependency** remains outstanding and is
tracked rather than clarified: the platform token verifier (R9). It does not block implementation —
the seam and its deny-by-default behaviour are fully specified — but it does block deployment.
