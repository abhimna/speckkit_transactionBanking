<!--
Sync Impact Report
==================
Version change: (unversioned template) → 1.0.0
Bump rationale: Initial ratification. All template placeholders replaced with concrete,
enforceable governance for the Transaction Banking Platform.

Modified principles:
  - [PRINCIPLE_1_NAME] → I. Spec-Driven Delivery
  - [PRINCIPLE_2_NAME] → II. Test-First (NON-NEGOTIABLE)
  - [PRINCIPLE_3_NAME] → III. Correctness & Idempotency of Money Movement (NON-NEGOTIABLE)
  - [PRINCIPLE_4_NAME] → IV. Auditability & Observability
  - [PRINCIPLE_5_NAME] → V. Security & Data Protection

Added sections:
  - Additional Constraints & Technology Standards (was [SECTION_2_NAME])
  - Development Workflow & Quality Gates (was [SECTION_3_NAME])
  - Governance (populated)

Removed sections: none

Deferred TODOs:
  - TODO(REGULATORY_SCOPE): Confirm the specific regulatory regimes in scope (e.g. PSD2, ISO 20022,
    SWIFT CSP, PCI DSS, local central-bank reporting). Section "Additional Constraints" names them
    generically until confirmed.
-->

# Transaction Banking Platform Constitution

## Core Principles

### I. Spec-Driven Delivery

Every change MUST originate from a written specification before any implementation code is authored.
The chain `spec.md` → `plan.md` → `tasks.md` → implementation is mandatory and MUST NOT be shortened.
Ambiguity in a spec MUST be resolved and recorded in the spec itself, not decided implicitly during
coding. If implementation reveals that the spec is wrong or incomplete, work stops, the spec is
amended, and only then does implementation resume.

Rationale: In a banking system the cost of a misunderstood requirement is settled money in the wrong
place. Written specs make requirements reviewable by risk, compliance, and operations before code
exists, and they make every behavior traceable to an approved decision.

### II. Test-First (NON-NEGOTIABLE)

Tests MUST be written before the implementation they cover, MUST be observed to fail, and only then
may implementation proceed. The Red-Green-Refactor cycle is strictly enforced. Every user-facing
behavior in a spec MUST map to at least one automated test. Bug fixes MUST begin with a failing
regression test that reproduces the defect. Merging code whose tests were written after the fact, or
adjusting a test to match observed behavior rather than specified behavior, is a violation.

Rationale: Tests written first encode the specification; tests written afterward encode the
implementation, including its bugs. Only the former can catch a defect the author did not anticipate.

### III. Correctness & Idempotency of Money Movement (NON-NEGOTIABLE)

Any operation that creates, modifies, or settles a financial position MUST satisfy all of:

- **Idempotency**: every mutating request carries a caller-supplied idempotency key; replaying a
  request with the same key MUST produce the same outcome and MUST NOT duplicate the effect.
- **Atomicity**: a transaction either completes in full or leaves no partial state. Multi-step flows
  MUST use an explicit, recoverable pattern (saga with compensations, outbox, or a single ACID
  transaction) — never a best-effort sequence of independent writes.
- **Exact arithmetic**: monetary amounts MUST use fixed-point decimal types with an explicit currency.
  Binary floating point for monetary values is forbidden. Cross-currency operations MUST record the
  rate and its source.
- **Double-entry integrity**: ledger entries MUST balance to zero per transaction, and balances MUST
  be derivable from the entry history rather than stored as the sole source of truth.
- **Immutability**: posted entries are never updated or deleted; corrections are made by reversal and
  re-posting.

Rationale: These are the properties that distinguish a ledger from a database. Every one of them
prevents a specific, well-documented class of production incident: duplicate payments on retry,
half-applied transfers after a crash, cent-level drift from float rounding, and silently rewritten
history.

### IV. Auditability & Observability

Every state-changing operation MUST emit an immutable audit record capturing actor, timestamp
(UTC, ISO 8601), operation, before/after state reference, and correlation ID. Correlation IDs MUST
propagate across every service hop and appear in every log line. Logs MUST be structured
(machine-parseable key/value or JSON) and MUST NOT contain full account numbers, credentials, or
personally identifying data beyond what the audit requirement demands. Every service MUST expose
health and readiness endpoints and metrics for request rate, error rate, and latency.

Rationale: A transaction banking platform must be able to answer "what happened to this payment, and
who authorized it?" years after the fact, under audit, without access to the running system.

### V. Security & Data Protection

Security controls are requirements, not enhancements:

- All external and inter-service traffic MUST use TLS. Unauthenticated mutating endpoints are
  forbidden.
- Authorization MUST be enforced server-side on every request, at the resource level. Client-side or
  gateway-only checks are insufficient.
- Secrets MUST come from a secrets manager or injected environment configuration. Committing a
  credential, key, or token to the repository is a build-breaking violation.
- Sensitive data MUST be encrypted at rest and masked in all logs, error messages, and non-production
  environments. Production data MUST NOT be copied into non-production environments unmasked.
- All inputs MUST be validated and constrained at the service boundary before use.
- Dependencies MUST be pinned and scanned; a known-exploitable vulnerability blocks release.

Rationale: The platform holds customer funds and customer identity. A single unenforced authorization
check or leaked credential is a reportable breach, not a bug.

## Additional Constraints & Technology Standards

**Language and runtime**: Python is the primary implementation language. Code MUST include type hints
on all public functions and MUST pass static type checking. Formatting and linting are enforced by
`ruff`; `pytest` is the test framework. Dependencies are declared explicitly with pinned versions.

**Data**: Monetary values use `decimal.Decimal` (or an equivalent fixed-point type) with an explicit
currency code, never `float`. All timestamps are stored and transmitted in UTC. Schema changes ship as
reversible, versioned migrations.

**Interfaces**: Service APIs are contract-defined and versioned. Breaking changes to a published
contract require a new version; consumers are never broken in place.

**Regulatory**: The platform MUST satisfy applicable financial regulation for data retention,
transaction reporting, and customer data handling.
TODO(REGULATORY_SCOPE): Enumerate the specific regimes in scope (e.g. PSD2, ISO 20022, SWIFT CSP,
PCI DSS, local central-bank reporting) and the retention periods each imposes.

## Development Workflow & Quality Gates

**Workflow**: Feature work follows `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` →
`/speckit-tasks` → `/speckit-implement`. Each stage's artifact MUST be reviewed before the next begins.

**Gates** — all MUST pass before merge:

1. Every task in `tasks.md` for the feature is complete or explicitly deferred with a written reason.
2. The full automated test suite passes; no test is skipped or marked expected-failure without a
   linked issue.
3. Lint, format, and type checks pass with zero errors.
4. Code review by at least one engineer other than the author. Changes touching ledger posting,
   settlement, authorization, or cryptography require a second reviewer.
5. No secrets, credentials, or unmasked production data in the diff.
6. Constitution compliance is confirmed by the reviewer; any deviation is documented and justified in
   the pull request.

**Deployment**: Changes deploy through non-production environments first. Releases affecting money
movement MUST have a documented rollback or compensation procedure before deployment.

## Governance

This constitution supersedes all other development practices, conventions, and preferences. Where a
team habit conflicts with this document, this document wins.

**Amendment procedure**: Amendments MUST be proposed as a pull request modifying this file, MUST state
the rationale and the migration impact on in-flight work, and MUST be approved by the project
maintainers before merge. Amendments take effect on merge and apply to all work started thereafter.

**Versioning policy**: This constitution is versioned with semantic versioning.
MAJOR — a principle is removed or redefined in a backward-incompatible way, or governance is
restructured. MINOR — a new principle or section is added, or existing guidance is materially
expanded. PATCH — clarifications, wording, and typo fixes that do not change meaning.

**Compliance review**: Every pull request review MUST verify compliance with these principles.
Complexity that appears to violate a principle MUST be justified in writing in the pull request, and
the reviewer MUST either accept the justification or reject the change. Unjustified violations are
blocking. Principles marked NON-NEGOTIABLE admit no exceptions and cannot be waived by reviewer
discretion; changing them requires an amendment.

**Version**: 1.0.0 | **Ratified**: 2026-08-30 | **Last Amended**: 2026-08-30
