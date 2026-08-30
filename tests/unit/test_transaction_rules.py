from transaction_summary.domain.rules import validate_raw_request

GOOD_TXN = {"date": "2026-03-04", "description": "Corner Shop", "amount": "42.10", "category": "groceries", "direction": "debit"}


def _request(txn: dict) -> dict:
    return {"month": "2026-03", "currency": "GBP", "transactions": [txn]}


def _codes(raw, field=None):
    violations = validate_raw_request(raw)
    return {v.code for v in violations if field is None or v.field == field}


class TestTransactionRules:
    def test_missing_field(self):
        for missing in ("date", "description", "amount", "category", "direction"):
            txn = {**GOOD_TXN, missing: None}
            assert "field_missing" in _codes(_request(txn), missing), f"expected field_missing for {missing}"

    def test_unreal_calendar_date(self):
        txn = {**GOOD_TXN, "date": "2026-02-30"}
        assert "date_invalid" in _codes(_request(txn), "date")

    def test_malformed_date_string(self):
        txn = {**GOOD_TXN, "date": "not-a-date"}
        assert "date_invalid" in _codes(_request(txn), "date")

    def test_non_numeric_amount(self):
        txn = {**GOOD_TXN, "amount": "abc"}
        assert "amount_not_a_number" in _codes(_request(txn), "amount")

    def test_zero_amount_rejected(self):
        txn = {**GOOD_TXN, "amount": "0"}
        assert "amount_not_positive" in _codes(_request(txn), "amount")

    def test_negative_amount_rejected(self):
        txn = {**GOOD_TXN, "amount": "-42.10"}
        assert "amount_not_positive" in _codes(_request(txn), "amount")

    def test_over_precise_amount_rejected(self):
        txn = {**GOOD_TXN, "amount": "42.101"}
        assert "amount_precision_exceeded" in _codes(_request(txn), "amount")

    def test_empty_description_rejected(self):
        txn = {**GOOD_TXN, "description": "   "}
        assert "description_empty" in _codes(_request(txn), "description")

    def test_over_long_description_rejected(self):
        txn = {**GOOD_TXN, "description": "x" * 501}
        assert "description_too_long" in _codes(_request(txn), "description")

    def test_unknown_category_rejected(self):
        txn = {**GOOD_TXN, "category": "petrol"}
        assert "category_unknown" in _codes(_request(txn), "category")

    def test_invalid_direction_rejected(self):
        txn = {**GOOD_TXN, "direction": "sideways"}
        assert "direction_invalid" in _codes(_request(txn), "direction")

    def test_valid_transaction_produces_no_violations(self):
        assert validate_raw_request(_request(GOOD_TXN)) == []
