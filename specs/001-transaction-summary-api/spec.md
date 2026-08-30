# Feature Specification: Transaction Summary API

**Feature Branch**: `main` (no `before_specify` branch hook configured; spec directory is `specs/001-transaction-summary-api`)

**Created**: 2026-08-30

**Status**: Draft

**Input**: User description: "Build a transaction summary API for a banking application. A customer should be able to request a monthly summary of their transactions. The response should contain: a concise plain-English summary of the customer's spending during the month, spending totals grouped by category, and one personalized saving suggestion. The customer should provide a month and their transaction data. Transactions contain date, description, amount, category. The system should handle income and expenses appropriately. The summary should be understandable to a normal banking customer. Invalid transaction data should be rejected with useful validation errors. The API should return a predictable JSON response. The feature should be designed so that a future version could replace the deterministic summary generation with an AI/LLM-based summarizer without changing the public API."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See where my money went last month (Priority: P1)

A banking customer wants to understand their spending for a specific month. They submit the month
they care about along with their transactions for that month. They receive back a breakdown showing
how much they spent in each category, how much money came in, how much went out, and what they were
left with.

**Why this priority**: This is the factual core of the feature. Category totals and income/expense
figures are the foundation everything else is built on — the narrative and the suggestion both
describe these numbers. A banking app can render a complete, useful monthly breakdown screen from
this alone, so it is a shippable slice by itself.

**Independent Test**: Submit a month and a set of transactions containing both income and expenses
across several categories. Verify the response reports the correct total per expense category, the
correct total income, the correct total expenses, and the correct net position, with categories
ordered from largest spend to smallest.

**Acceptance Scenarios**:

1. **Given** a request for March 2026 containing 12 transactions across 4 expense categories and 1
   salary payment, **When** the customer requests a summary, **Then** the response contains one entry
   per expense category with the correct total, plus separate totals for income, expenses, and net.
2. **Given** transactions where two entries share the same category, **When** the summary is produced,
   **Then** those entries are combined into a single category total.
3. **Given** a month containing only income and no expenses, **When** the summary is produced, **Then**
   the category breakdown is empty, total expenses is zero, and the response is still well-formed.
4. **Given** a month with no transactions at all, **When** the summary is produced, **Then** the
   response is returned successfully with zero totals and an empty category breakdown rather than an
   error.
5. **Given** any successful request, **When** the response is returned, **Then** every expense category
   total is accompanied by its share of total spending.
6. **Given** a request for March 2026 that includes transactions dated in April 2026, **When** the
   summary is produced, **Then** those April transactions are included in the totals and the response
   is labelled March 2026, with no filtering and no warning.

---

### User Story 2 - Be told clearly when my data is wrong (Priority: P2)

A developer integrating with the API sends transaction data that is malformed — a missing amount, an
unparseable date, an empty description. Instead of a vague failure or a silently wrong summary, they
receive a response that names each problem, says which transaction it came from, and explains what
was expected.

**Why this priority**: This ranks above the generated narrative because a summary computed from bad
data is worse than no summary at all — it presents wrong figures to a customer with full confidence.
Rejecting bad input before any money figures are computed is required by the project constitution's
correctness principle. It is also the difference between an API an integrator can adopt and one they
have to guess at.

**Independent Test**: Submit a request containing several distinct defects across different
transactions. Verify the request is rejected, that every defect is reported (not just the first), and
that each reported error identifies the transaction position, the field, and a human-readable reason.

**Acceptance Scenarios**:

1. **Given** a request where transaction 3 has a missing amount and transaction 7 has an unparseable
   date, **When** the request is submitted, **Then** it is rejected and both problems are reported in
   a single response, each naming its transaction position and field.
2. **Given** a request where any single transaction is invalid, **When** the request is submitted,
   **Then** no summary is produced for any transaction — the request is rejected as a whole.
3. **Given** a request with a malformed month value, **When** the request is submitted, **Then** it is
   rejected with an error naming the month field and the expected format.
4. **Given** a request with a valid structure but an amount of zero or a negative amount, **When** the
   request is submitted, **Then** it is rejected with an error explaining that amounts must be positive
   and that direction carries the sign.
5. **Given** a transaction carrying a category outside the published vocabulary, **When** the request is
   submitted, **Then** it is rejected with an error naming the unrecognised value.
6. **Given** a debit transaction categorised as `salary`, **When** the request is submitted, **Then** it
   is rejected with an error explaining that the direction and category disagree.
7. **Given** any rejected request, **When** the error response is returned, **Then** it uses the same
   predictable structure as every other error response from this endpoint.

---

### User Story 3 - Read a plain-English summary and get one thing to act on (Priority: P3)

The customer reads a short paragraph, written the way a person would say it, describing what their
month looked like financially. Below it sits a single suggestion for saving money, based on what they
actually spent — not generic advice.

**Why this priority**: This is the highest-value differentiator but depends on both prior slices: it
narrates the figures from Story 1 and is only trustworthy once Story 2 guarantees the figures are
sound. It is also the part designed to be replaced later by an AI-generated version, so isolating it
as its own slice keeps that swap contained.

**Independent Test**: Submit a month of realistic transactions and verify the response contains a
narrative paragraph that states real figures drawn from that data, uses no financial jargon, and is
accompanied by exactly one saving suggestion that references a category the customer actually spent
in.

**Acceptance Scenarios**:

1. **Given** a month where dining is the largest expense category, **When** the summary is produced,
   **Then** the narrative mentions the total spent and the largest category by name, and the saving
   suggestion targets a category the customer actually spent money in.
2. **Given** a month where expenses exceeded income, **When** the summary is produced, **Then** the
   narrative states plainly that the customer spent more than they received.
3. **Given** the same request submitted twice, **When** both summaries are produced by the default
   generator, **Then** the narrative and suggestion are identical both times.
4. **Given** a month with no expenses, **When** the summary is produced, **Then** the narrative and the
   suggestion are still present and sensible rather than empty or nonsensical.
5. **Given** the summary generator is swapped for an alternative, **When** the same request is
   submitted, **Then** the response has exactly the same field structure as before — only the wording
   of the narrative and suggestion differs.

---

### Edge Cases

- **No transactions**: an empty transaction list returns a valid, zeroed summary rather than an error.
- **Income only / expenses only**: either extreme produces a well-formed response with the other side
  reported as zero.
- **Dates outside the requested month**: included in all figures exactly like any other transaction
  (FR-006). A caller who submits April data while asking for March receives a summary labelled March
  that contains April spending — the system cannot detect this and does not try to.
- **All transactions outside the requested month**: still produces a full, successful summary labelled
  with the requested month. Nothing signals the mismatch.
- **Duplicate-looking transactions**: two transactions with identical date, description, amount,
  direction, and category are treated as two genuine transactions, not deduplicated.
- **Zero or negative amounts**: rejected as invalid. Amounts are always positive; direction carries the
  sign (FR-007a).
- **Very large submissions**: a request exceeding the transaction cap is rejected with a clear limit
  error rather than processed slowly or partially.
- **Unrecognised category**: rejected, with the error naming the unrecognised value so the integrator
  can correct it against the published vocabulary.
- **Direction/category mismatch**: a debit tagged `salary`, or a credit tagged `groceries`, is
  rejected rather than silently counted on the wrong side of the ledger.
- **Mixed currencies**: a request containing more than one currency is rejected; a summary that adds
  different currencies together would be meaningless.
- **Extreme values**: very large amounts and amounts with more precision than the currency allows are
  rejected rather than silently rounded.
- **Month boundaries**: February in a leap year, and months with 30 vs 31 days, are all handled by the
  same rules with no special-casing.
- **Awkward descriptions**: empty descriptions are rejected; very long or non-Latin-script descriptions
  are accepted and never break the response.
- **A category with a single transaction**: still appears in the breakdown as its own category.
- **All spending in one category**: that category's share of total spending is 100%.

## Requirements *(mandatory)*

### Functional Requirements

**Request handling**

- **FR-001**: System MUST accept a summary request consisting of a target month and a list of
  transactions supplied by the caller.
- **FR-002**: System MUST identify the target month unambiguously by calendar year and month.
- **FR-003**: Each transaction MUST carry a date, a description, an amount, and a category.
- **FR-004**: System MUST compute the summary solely from the transactions supplied in the request,
  without consulting or requiring any stored account history.
- **FR-005**: Each transaction's category MUST be a value drawn from a closed vocabulary the system
  defines. A category outside that vocabulary is a validation error naming the offending value.
  - **FR-005a**: The vocabulary MUST be partitioned into expense categories and income categories.
    Working set — expense: `groceries`, `dining`, `transport`, `housing`, `utilities`,
    `entertainment`, `shopping`, `health`, `education`, `travel`, `other_expense`; income: `salary`,
    `refund`, `transfer_in`, `other_income`. The exact membership is a planning decision; the closed
    nature of the set is not.
  - **FR-005b**: The vocabulary MUST be published to callers so an integrator can validate before
    sending.
  - **FR-005c**: Adding a category to the vocabulary MUST NOT break existing callers; removing or
    renaming one is a breaking contract change and MUST be versioned as such.
- **FR-006**: System MUST include every supplied transaction in the summary regardless of its date.
  The requested month is a label that is echoed back in the response; it MUST NOT be used to filter,
  exclude, or reject transactions.
  - **FR-006a**: The caller is responsible for supplying only the transactions they want summarised.
    The system performs no date-range filtering of any kind.
- **FR-007**: System MUST distinguish income from expenses by an explicit direction field on each
  transaction, carrying one of exactly two values: money in (credit) or money out (debit).
  - **FR-007a**: Transaction amounts MUST always be positive. Direction, never the sign of the amount,
    determines whether money came in or went out.
  - **FR-007b**: A transaction's direction and its category MUST agree — an expense category on a
    credit, or an income category on a debit, is a validation error explaining the mismatch.
- **FR-008**: System MUST reject a request containing transactions in more than one currency.
- **FR-009**: System MUST reject requests exceeding a documented maximum transaction count, stating the
  limit in the error.
- **FR-010**: System MUST require the caller to be authenticated and MUST authorise the request before
  processing it.

**Validation**

- **FR-011**: System MUST validate every transaction before computing any figures, and MUST reject the
  entire request if any transaction is invalid.
- **FR-012**: System MUST report all validation failures found in a request together, not only the
  first one encountered.
- **FR-013**: Each validation error MUST identify the position of the offending transaction within the
  submitted list, the field at fault, and a reason phrased so a developer can fix it without reading
  source code.
- **FR-014**: System MUST reject: missing required fields, dates that are not real calendar dates,
  amounts that are not valid numbers, zero or negative amounts, amounts with more decimal places than
  the currency permits, empty descriptions, categories outside the published vocabulary, a direction
  value other than credit or debit, and a direction that contradicts the transaction's category.
- **FR-015**: System MUST use the same response structure for every rejection, so callers can handle
  errors uniformly.

**Summary output**

- **FR-016**: System MUST return spending totals grouped by category, covering expenses only.
- **FR-017**: System MUST report, for each category, its total and its percentage share of total
  spending.
- **FR-018**: System MUST order the category breakdown from largest spend to smallest.
- **FR-019**: System MUST report total income, total expenses, and the net position for the month as
  separate figures.
- **FR-020**: System MUST report the number of transactions the summary is based on.
- **FR-021**: System MUST return a narrative summary written in plain English, free of financial
  jargon, that references the customer's actual figures.
- **FR-022**: System MUST return exactly one saving suggestion, grounded in the customer's own spending
  rather than generic advice.
- **FR-023**: System MUST return the same set of response fields for every successful request,
  regardless of the data submitted. Fields are never omitted; empty results are represented as zero or
  empty collections.
- **FR-024**: System MUST represent all monetary values exactly, with no rounding drift, and MUST state
  the currency alongside them.

**Extensibility**

- **FR-025**: The narrative summary and the saving suggestion MUST be produced by a replaceable
  generator selected at configuration time, so that an alternative generator can be substituted
  without any change to the request or response contract.
- **FR-026**: The generator MUST receive only the computed figures and validated transactions as its
  input, so that a future generator needs no additional data source to function.
- **FR-027**: The default generator MUST be deterministic: identical input produces identical narrative
  and suggestion text every time.
- **FR-028**: Category totals, income, expense, and net figures MUST be computed independently of the
  generator, so that swapping the generator cannot change any monetary figure in the response.

**Operational**

- **FR-029**: System MUST NOT retain submitted transaction data after the response is returned.
- **FR-030**: System MUST NOT write transaction descriptions, amounts, or any customer-identifying data
  into logs.
- **FR-031**: Every request MUST carry a correlation identifier through to all log output, so a request
  can be traced without exposing its contents.

### Key Entities *(include if feature involves data)*

- **Summary Request**: What the customer submits — the month to label the summary with, and the
  transactions to summarise. Self-contained; carries everything needed to produce a response.
- **Transaction**: A single money movement. Has a date, a description of what it was, a positive
  amount, a category from the published vocabulary, and an explicit direction (money in or money out).
  Direction, not the amount's sign, determines which side of the ledger it falls on.
- **Category Vocabulary**: The closed set of categories the system accepts, each declared as either an
  expense category or an income category. Published to callers; additive changes only.
- **Category Total**: One line of the breakdown — a category, the total spent in it that month, and
  what share of total spending it represents.
- **Monthly Totals**: The month's headline figures — money in, money out, net position, and how many
  transactions those figures cover.
- **Narrative Summary**: The plain-English paragraph describing the month, produced by the replaceable
  generator.
- **Saving Suggestion**: A single actionable recommendation tied to a category the customer spent in,
  produced by the replaceable generator.
- **Validation Error**: One rejected field — which transaction it belongs to, which field, and why it
  failed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer reading the narrative summary can state, without help, how much they spent
  that month and which category they spent the most in — verified with 9 out of 10 test readers who
  have no financial background.
- **SC-002**: Every monetary figure in the response reconciles exactly against the submitted
  transactions, with zero discrepancy across a suite of at least 50 varied test scenarios including
  income-only, expense-only, and empty months.
- **SC-003**: A developer integrating against the documented contract can submit a valid request and
  interpret the response without asking a follow-up question, measured on first-time integrators.
- **SC-004**: For every invalid request in the validation test suite, the returned errors are
  sufficient to correct the request on the first retry, with no second rejection for a defect that was
  present but unreported the first time.
- **SC-005**: A summary of a typical month is returned fast enough to feel instant to a customer
  opening their statement screen — under one second for 95% of requests covering up to 500
  transactions.
- **SC-006**: Replacing the default summary generator with an alternative requires no change to the
  request or response contract, demonstrated by the full contract test suite passing unmodified
  against both generators.
- **SC-007**: The same request submitted repeatedly to the default generator returns byte-identical
  output every time, across 100 consecutive runs.
- **SC-008**: No log line produced while serving any request in the test suite contains a transaction
  description, an amount, or any customer identifier.
- **SC-009**: Every submitted transaction is reflected in the response — the transaction count returned
  equals the count submitted in 100% of successful requests, including those containing dates outside
  the requested month. No transaction is ever silently dropped.
- **SC-010**: A caller who mislabels a transaction's direction or uses a category outside the
  vocabulary is told so at validation time in 100% of cases, rather than receiving a summary computed
  from the mislabelled data.

## Assumptions

- **Transactions come from the caller, not from storage.** The request is self-contained; the system
  holds no account history and performs no lookups. This follows directly from the description's
  "the customer should provide a month and their transaction data."
- **The endpoint is authenticated using the platform's standard mechanism.** The feature does not
  define its own authentication scheme; it inherits whatever the platform uses, as required by the
  constitution's security principle.
- **Stateless and non-persistent.** Nothing submitted is stored. This keeps the feature clear of data
  retention obligations and is the simplest reading of the description.
- **Single currency per request.** Summing across currencies would produce a meaningless total, so
  mixed-currency requests are rejected rather than converted. Currency conversion is out of scope.
- **The month is a label, not a filter (decided, FR-006).** Every submitted transaction is included in
  the figures whatever its date. The consequence is accepted deliberately: if a caller submits
  transactions from outside the requested month, the response will be labelled with one month while
  reporting another month's money, and the system has no way to detect or flag this. Correct scoping of
  the transaction list is entirely the caller's responsibility, and the API documentation MUST state
  this plainly so integrators do not assume filtering they are not getting.
- **Categories are a closed, system-owned vocabulary (decided, FR-005).** The system defines the valid
  categories rather than accepting the caller's own labels. This keeps the breakdown and the saving
  suggestion predictable and testable, at the cost of requiring callers to map their own taxonomy onto
  ours before sending.
- **Direction is explicit, amounts are always positive (decided, FR-007).** A `credit`/`debit` field
  determines whether money came in or went out. Sign conventions differ between banks, so relying on a
  negative amount to mean "expense" would let a caller's convention mismatch produce a confidently
  wrong summary; an explicit field makes that mistake catchable at validation instead.
- **The saving suggestion is informational.** It is a spending observation, not regulated financial
  advice, and is worded accordingly.
- **Exactly one suggestion.** The description says "one personalized saving suggestion," so the
  response carries a single suggestion — not a list, and not zero.
- **Expenses only in the category breakdown.** "Spending totals grouped by category" describes money
  going out; income is reported separately in the headline totals rather than as a spending category.
- **The narrative is generated from the figures, not from raw text analysis.** The default generator
  composes sentences from computed aggregates, which is what makes it deterministic and what makes an
  AI generator a drop-in alternative later.
- **A maximum transaction count applies.** A cap is assumed for predictable response times; the exact
  figure is a planning decision, with 10,000 as a working default.
- **English-language output for v1.** Localisation of the narrative and suggestion is out of scope.
- **No historical comparison.** The summary covers the submitted month only; month-over-month trends
  would require stored history, which this feature does not have.
