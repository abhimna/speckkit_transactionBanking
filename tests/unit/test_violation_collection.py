"""The single most important test in this codebase.

Idiomatic framework validation (Pydantic's model_validator, for instance) short-circuits: if a
field validator fails, cross-field validation on that same object never runs. That would mean a
transaction with two simultaneous defects reports only one of them — the caller fixes it,
resubmits, and is rejected a second time for a defect that was present all along. SC-004
forbids exactly that. This test is what separates a correct validator from a plausible one.
"""

from transaction_summary.domain.rules import validate_raw_request


def test_single_transaction_with_two_defects_reports_both():
    raw = {
        "month": "2026-03",
        "currency": "GBP",
        "transactions": [
            {
                "date": "2026-03-04",
                "description": "Fuel",
                "amount": "-42.10",
                "category": "petrol",
                "direction": "debit",
            }
        ],
    }
    violations = validate_raw_request(raw)
    codes = {v.code for v in violations}
    assert "amount_not_positive" in codes
    assert "category_unknown" in codes
    assert len(violations) == 2


def test_request_and_transaction_level_defects_both_reported_together():
    raw = {
        "month": "not-a-month",
        "currency": "GBP",
        "transactions": [
            {"date": "2026-02-30", "description": "x", "amount": "10.00", "category": "dining", "direction": "debit"},
        ],
    }
    violations = validate_raw_request(raw)
    codes = {(v.index, v.code) for v in violations}
    assert (None, "month_malformed") in codes
    assert (0, "date_invalid") in codes


def test_five_distinct_defects_across_the_request_all_surface_together():
    raw = {
        "month": "2026-03",
        "currency": "GBX",
        "transactions": [
            {"date": "2026-03-01", "description": "Salary", "amount": "3200.00", "category": "salary", "direction": "credit"},
            {"date": "2026-03-02", "description": "Rent", "amount": "1150.00", "category": "housing", "direction": "debit"},
            {"date": "2026-03-04", "description": "Fuel", "amount": "-42.10", "category": "petrol", "direction": "debit"},
            {"date": "2026-02-30", "description": "Broken date", "amount": "10.00", "category": "dining", "direction": "debit"},
            {"date": "2026-03-06", "description": "Payslip", "amount": "50.00", "category": "salary", "direction": "debit"},
        ],
    }
    violations = validate_raw_request(raw)
    seen = {(v.index, v.code) for v in violations}
    assert (None, "currency_unknown") in seen
    assert (2, "amount_not_positive") in seen
    assert (2, "category_unknown") in seen
    assert (3, "date_invalid") in seen
    assert (4, "direction_category_mismatch") in seen
    assert len(violations) == 5
