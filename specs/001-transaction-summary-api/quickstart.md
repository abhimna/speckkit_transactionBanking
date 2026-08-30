# Quickstart: Transaction Summary API

**Date**: 2026-08-30 | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

How to run the service and prove the feature works end to end. Field-by-field details live in
[data-model.md](./data-model.md) and [contracts/openapi.yaml](./contracts/openapi.yaml); this document
is the run-and-verify guide.

> **Status**: none of this is runnable yet — implementation happens in `/speckit-implement`, after
> `/speckit-tasks`. These are the commands and expected outcomes that implementation must satisfy.

---

## Prerequisites

- Python 3.11 (the repository's `.venv` is already on 3.11.0)
- No database, no message broker, no external service. The feature is stateless by design (FR-029), so
  there is nothing to stand up alongside it.

```bash
.venv/bin/pip install -r requirements.txt      # note: currently misspelled requiements.txt in repo root
```

---

## Running the tests

Tests come first — every one of them is written before the code it covers (Principle II), so a clean
run against an empty implementation is expected to fail loudly and specifically.

```bash
.venv/bin/pytest                               # full suite
.venv/bin/pytest tests/unit -q                 # fast inner loop
.venv/bin/pytest tests/contract -q             # schema + cross-generator contract
.venv/bin/pytest tests/integration -q          # end-to-end through HTTP
.venv/bin/ruff check . && .venv/bin/mypy src   # lint + types
```

---

## Running the service

```bash
export SUMMARY_GENERATOR=deterministic
export AUTH_VERIFIER=dev-static                # see "About authentication" below
.venv/bin/uvicorn transaction_summary.api.app:create_app --factory --reload
```

Confirm it is up:

```bash
curl -s localhost:8000/health   # {"status":"ok"}
curl -s localhost:8000/ready    # {"status":"ready"} — 503 if no token verifier is configured
```

**About authentication.** The service denies every request by default. There is no real token verifier
in this repository yet (research R9), and the default deliberately fails closed rather than open, so an
unconfigured deployment refuses traffic instead of serving customer financial data to anyone who asks.
For local work, `AUTH_VERIFIER=dev-static` accepts a fixed development token. It must never be set in
any deployed environment, and `/ready` reports not-ready when no verifier is configured at all.

---

## Scenario 1 — The happy path (US1 + US3)

```bash
curl -s -X POST localhost:8000/v1/summaries/monthly \
  -H 'Authorization: Bearer dev-token' \
  -H 'Content-Type: application/json' \
  -H 'X-Correlation-Id: quickstart-1' \
  -d @specs/001-transaction-summary-api/contracts/summary-request.example.json | jq
```

**Expected**: HTTP 200, matching
[`summary-response.example.json`](./contracts/summary-response.example.json) exactly. That file is not
illustrative — its arithmetic has been verified against the request, and the contract test suite
asserts the service reproduces it.

What to check by eye:

- `totals.income` `3289.99`, `totals.expenses` `1612.20`, `totals.net` `1677.79`, count `12`
- Six category rows, `housing` first, ordered by total descending
- Category totals sum to `1612.20`; `share_of_spending` values sum to exactly `100.0`
- `narrative` reads like a person wrote it and quotes the real figures
- `suggestion.category` is `dining` — **not** `housing`, despite housing being 71.3% of spending.
  Suggesting someone spend less on rent is grounded in their data and useless to them (research R12)
- Every monetary value is a JSON **string**, never a bare number
- `X-Correlation-Id: quickstart-1` echoed on the response

## Scenario 2 — Validation reports everything at once (US2)

The point of this scenario is not that bad input is rejected; it is that a caller is never rejected
twice for defects that were present simultaneously (SC-004).

```bash
curl -s -X POST localhost:8000/v1/summaries/monthly \
  -H 'Authorization: Bearer dev-token' -H 'Content-Type: application/json' \
  -d '{"month":"2026-03","currency":"GBX","transactions":[
        {"date":"2026-03-01","description":"Salary","amount":"3200.00","category":"salary","direction":"credit"},
        {"date":"2026-03-02","description":"Rent","amount":"1150.00","category":"housing","direction":"debit"},
        {"date":"2026-03-04","description":"Fuel","amount":"-42.10","category":"petrol","direction":"debit"},
        {"date":"2026-02-30","description":"Broken date","amount":"10.00","category":"dining","direction":"debit"},
        {"date":"2026-03-06","description":"Payslip","amount":"50.00","category":"salary","direction":"debit"}
      ]}' | jq
```

**Expected**: HTTP 422 shaped like
[`validation-error.example.json`](./contracts/validation-error.example.json), reporting **all** of:

| Where | Problem |
|-------|---------|
| request | `GBX` is not a real ISO 4217 code |
| index 2 | amount is negative — direction carries the sign, not the amount |
| index 2 | `petrol` is not in the vocabulary — **reported alongside the amount error on the same transaction**, which is the behaviour the custom validator exists for |
| index 3 | `2026-02-30` is not a real date |
| index 4 | `debit` contradicts `salary`, an income category |

The critical check is index 2 carrying **two** violations. Idiomatic framework validation short-circuits
and would report only the first, so this single assertion is what distinguishes a correct
implementation from a plausible one.

## Scenario 3 — The month is a label, not a filter (FR-006)

```bash
curl -s -X POST localhost:8000/v1/summaries/monthly \
  -H 'Authorization: Bearer dev-token' -H 'Content-Type: application/json' \
  -d '{"month":"2026-03","currency":"GBP","transactions":[
        {"date":"2026-04-11","description":"April groceries","amount":"50.00","category":"groceries","direction":"debit"}
      ]}' | jq '.month, .totals'
```

**Expected**: HTTP 200, `month` is `"2026-03"`, `expenses` is `"50.00"`, `transaction_count` is `1`.
The April transaction is included and nothing warns about it.

This is the accepted consequence of the FR-006 decision, verified rather than assumed: scoping the
list is the caller's job, and the service has no way to detect a mismatch. If this surprises an
integrator in practice, that is the signal to revisit the decision (see the carried risk note in
`checklists/requirements.md`).

## Scenario 4 — Empty month returns a summary, not an error

```bash
curl -s -X POST localhost:8000/v1/summaries/monthly \
  -H 'Authorization: Bearer dev-token' -H 'Content-Type: application/json' \
  -d '{"month":"2026-03","currency":"GBP","transactions":[]}' | jq
```

**Expected**: HTTP 200. Zeros throughout, `categories` an empty array, and `narrative` and `suggestion`
both present and sensible — `suggestion.category` and `estimated_monthly_saving` are `null`, the
message is a plain acknowledgement. No field is omitted (FR-023).

## Scenario 5 — Determinism (FR-027, SC-007)

```bash
for i in $(seq 1 20); do
  curl -s -X POST localhost:8000/v1/summaries/monthly \
    -H 'Authorization: Bearer dev-token' -H 'Content-Type: application/json' \
    -d @specs/001-transaction-summary-api/contracts/summary-request.example.json
done | sort -u | wc -l
```

**Expected**: `1`. Twenty identical requests produce one distinct response body.

## Scenario 6 — The generator swap (FR-025, the whole point)

`NullGenerator` (`tests/support/null_generator.py`) is a **test-only** second implementation —
`tests/conftest.py` registers it for the duration of the test suite. It is not present in a
standalone `uvicorn` process, so running `SUMMARY_GENERATOR=null` against a bare server 500s with
"not a registered summary generator" (this was caught during implementation by actually trying it,
not assumed). The rehearsal for a real generator swap therefore lives in the test suite itself:

```bash
.venv/bin/pytest tests/integration/test_generator_swap.py tests/contract/test_generator_contract.py -q
```

`test_generator_swap.py` spins up two app instances in-process — one per generator, both with
`NullGenerator` available because the test process has already imported `conftest.py` — submits the
identical request to both, and asserts:

**Expected**: `narrative` and `suggestion.message` differ. **Every other field is byte-identical**,
including every monetary figure and `share_of_spending`. Only `meta.generator` changes, from
`deterministic` to `null`.

This is the rehearsal for dropping in an LLM summarizer later. An LLM can write a different sentence;
FR-028 and the frozen aggregate types mean it cannot write a different number.

To see this outside the test suite against a real standalone server, register a second generator in
production code first — see `docs/generators.md` — then select it with `SUMMARY_GENERATOR=<name>`.

`test_generator_contract.py` is parameterised over every registered generator. The `NullGenerator`
test double exists so this suite has a second implementation from day one — with only one generator
registered it would pass vacuously and prove nothing (research R7).

## Scenario 7 — Nothing sensitive reaches the logs (FR-030, SC-008)

```bash
AUTH_VERIFIER=dev-static .venv/bin/uvicorn transaction_summary.api.app:create_app --factory > /tmp/svc.log 2>&1 &
# run Scenario 1, then:
grep -iE 'Corner Shop|Pizza night|3200\.00|1875\.40' /tmp/svc.log   # expect: no matches
grep 'correlation_id' /tmp/svc.log                                    # expect: at least one match
```

**Expected**: no transaction description, no amount, no customer identifier anywhere in the log. The
application's own log lines are structured JSON and each carries a `correlation_id` — uvicorn's own
startup banner and access log lines are plain text and are not ours to structure, so `grep -c` against
the whole file undercounts; check for presence, not that every line matches. Redaction is a processor
in the structlog chain rather than a call-site discipline, so adding a careless debug line cannot leak
a payload (research R10).

---

## Coverage of the spec's acceptance scenarios

| Spec scenario | Covered by |
|---------------|-----------|
| US1 1–5 (breakdown, merging, income-only, empty, shares) | Scenarios 1 and 4 |
| US1 6 (out-of-month included) | Scenario 3 |
| US2 1–2 (multi-defect, whole-request rejection) | Scenario 2 |
| US2 3–6 (month, amount, category, direction/category) | Scenario 2 |
| US2 7 (uniform error envelope) | Scenarios 2 and 6, plus `tests/contract/test_error_contract.py` |
| US3 1–2 (narrative grounding, overspend wording) | Scenario 1, plus a unit test for the overspend case |
| US3 3 (determinism) | Scenario 5 |
| US3 4 (sensible when no expenses) | Scenario 4 |
| US3 5 (structure survives generator swap) | Scenario 6 |
