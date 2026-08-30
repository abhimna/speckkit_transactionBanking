from transaction_summary.domain.rules import validate_raw_request

RAW = {
    "month": "2026-03",
    "currency": "GBX",
    "transactions": [
        {"date": "2026-02-30", "description": "x", "amount": "-1.00", "category": "petrol", "direction": "debit"},
        {"date": "2026-03-02", "description": "", "amount": "10.00", "category": "dining", "direction": "debit"},
    ],
}


def test_ordering_is_deterministic_across_repeated_calls():
    first = validate_raw_request(RAW)
    second = validate_raw_request(RAW)
    assert [(v.index, v.field, v.code) for v in first] == [(v.index, v.field, v.code) for v in second]


def test_request_level_violations_sort_before_transaction_level():
    violations = validate_raw_request(RAW)
    assert violations[0].index is None


def test_violations_sorted_by_index_then_field():
    violations = validate_raw_request(RAW)
    indexed = [(v.index, v.field) for v in violations if v.index is not None]
    assert indexed == sorted(indexed)
