# Transaction Summary API

A stateless HTTP endpoint that turns a month of a banking customer's transactions into a plain-English
summary: category spending totals, income/expense/net figures, and one personalized saving suggestion.

Full design documentation lives in [`specs/001-transaction-summary-api/`](specs/001-transaction-summary-api/):
[`spec.md`](specs/001-transaction-summary-api/spec.md) for requirements,
[`plan.md`](specs/001-transaction-summary-api/plan.md) for architecture,
[`research.md`](specs/001-transaction-summary-api/research.md) for the reasoning behind each design
decision, and [`quickstart.md`](specs/001-transaction-summary-api/quickstart.md) for runnable
verification scenarios.

## The one thing to know before integrating

**The `month` field is a label, not a filter.** Every transaction you submit is included in the
figures regardless of its date. If you send April transactions while asking for a March summary, you
get a summary labelled March that reports April's money — the service has no way to detect this and
does not try to. Scoping the transaction list to the month you actually want is your responsibility.
See research decision R6 in `research.md` for why this was a deliberate choice, not an oversight.

## Setup

Requires Python 3.11.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/pip install -e .
```

## Running the tests

```bash
.venv/bin/pytest                        # full suite
.venv/bin/pytest --cov                  # with the coverage gate (95% on src/transaction_summary/domain)
.venv/bin/pytest -m "not performance"   # skip the latency budget test
.venv/bin/ruff check .
.venv/bin/mypy src
.venv/bin/lint-imports                  # enforces domain/generators independence from api/schemas
```

## Running the service

```bash
export SUMMARY_GENERATOR=deterministic
export AUTH_VERIFIER=dev-static   # development only — never set this in a deployed environment
.venv/bin/uvicorn transaction_summary.api.app:create_app --factory --reload
```

```bash
curl -s localhost:8000/health
curl -s localhost:8000/ready
curl -s localhost:8000/v1/categories
```

### Authentication fails closed by default

There is no real platform token verifier wired into this repository yet. The default verifier denies
every request, so an unconfigured deployment refuses traffic rather than silently serving customer
financial data. **This must be resolved before deploying anywhere** — see research decision R9.

## Example request

```bash
curl -s -X POST localhost:8000/v1/summaries/monthly \
  -H 'Authorization: Bearer dev-token' \
  -H 'Content-Type: application/json' \
  -d @specs/001-transaction-summary-api/contracts/summary-request.example.json | jq
```

See [`contracts/openapi.yaml`](specs/001-transaction-summary-api/contracts/openapi.yaml) for the full
API contract, and [`quickstart.md`](specs/001-transaction-summary-api/quickstart.md) for seven
end-to-end scenarios covering the happy path, validation, the month-as-label behaviour, determinism,
and swapping the summary generator.

## Project layout

```text
src/transaction_summary/
├── domain/          # Money, categories, aggregation, validation rules — no web framework dependency
├── generators/       # The narrative/suggestion generator seam — see docs/generators.md
├── schemas/          # Pydantic request/response models (the HTTP boundary)
├── api/              # FastAPI app, routes, auth, error handling
└── observability/     # Structured logging with mandatory redaction
```

`domain` and `generators` are forbidden from importing `api` or `schemas` (enforced by
`lint-imports`), which is what makes the generator swap in `docs/generators.md` possible without
touching the public contract.

#HOW TO RUN

Here's how to get it running and hit it from a browser or Postman.

1. Start the server

cd /Users/abhisheksingh/dev/misc/speckkit_transactionBanking
SUMMARY_GENERATOR=deterministic AUTH_VERIFIER=dev-static \
  .venv/bin/uvicorn transaction_summary.api.app:create_app --factory --reload

It'll come up on http://127.0.0.1:8000.

AUTH_VERIFIER=dev-static matters — without it, auth defaults to deny-all and every request to the summary endpoint returns 401 regardless of what token you send (see README "Authentication fails closed by default"). With it set, the accepted token is literally dev-token.

2. From a browser

FastAPI auto-generates interactive docs — this is the easiest way to explore and test:

- Swagger UI: http://127.0.0.1:8000/docs — click "Try it out" on any endpoint, fill in the body, click Execute. For the summary endpoint, click the padlock icon first and enter dev-token as the Bearer token.
- ReDoc: http://127.0.0.1:8000/redoc — read-only version of the same docs.

Endpoints you can hit directly in a browser address bar (GET, no auth needed):
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/ready
- http://127.0.0.1:8000/v1/categories

3. From Postman

GET requests (no auth needed):
GET http://127.0.0.1:8000/health
GET http://127.0.0.1:8000/ready
GET http://127.0.0.1:8000/v1/categories

POST the summary endpoint:
POST http://127.0.0.1:8000/v1/summaries/monthly
- Headers tab: Content-Type: application/json
- Authorization tab: type = Bearer Token, token = dev-token
- Body tab → raw → JSON:

{
  "month": "2026-03",
  "currency": "GBP",
  "transactions": [
    { "date": "2026-03-01", "description": "Salary", "amount": "3200.00", "category": "salary", "direction": "credit" },
    { "date": "2026-03-02", "description": "Rent", "amount": "1150.00", "category": "housing", "direction": "debit" },
    { "date": "2026-03-04", "description": "Dinner", "amount": "95.45", "category": "dining", "direction": "debit" }
  ]
}

There's also a ready-made example request body at specs/001-transaction-summary-api/contracts/summary-request.example.json you can import directly.

Quick test to confirm it's working

curl -s localhost:8000/health
curl -s -X POST localhost:8000/v1/summaries/monthly \
  -H 'Authorization: Bearer dev-token' -H 'Content-Type: application/json' \
  -d @specs/001-transaction-summary-api/contracts/summary-request.example.json

One thing to remember: dev-token/dev-static is for local testing only — never set AUTH_VERIFIER=dev-static outside your own machine, since it accepts one hardcoded token for anyone.

✻ Sautéed for 19s · done 9:17 PM · 1 shell still running

❯ cd /Users/abhisheksingh/dev/misc/speckkit_transactionBanking
  SUMMARY_GENERATOR=deterministic AUTH_VERIFIER=dev-static \
    .venv/bin/uvicorn transaction_summary.api.app:create_app --factory --reload

  Ran 2 shell commands

Server's running in the background on http://127.0.0.1:8000 — health check returned 200.

You can now go hit it:
- Browser: http://127.0.0.1:8000/docs for the interactive Swagger UI
- Postman/curl: as described above, with Authorization: Bearer dev-token on the POST endpoint

It'll keep running with --reload, so any code changes you make will auto-restart it. Let me know when you want it stopped, or if anything doesn't behave as expected when you hit it.
