from transaction_summary.domain.rules import validate_raw_request


def _codes(violations, field=None):
    return {v.code for v in violations if field is None or v.field == field}


class TestRequestLevelRules:
    def test_malformed_month(self):
        raw = {"month": "March 2026", "currency": "GBP", "transactions": []}
        violations = validate_raw_request(raw)
        assert "month_malformed" in _codes(violations, "month")

    def test_month_out_of_range(self):
        raw = {"month": "2026-13", "currency": "GBP", "transactions": []}
        assert "month_malformed" in _codes(validate_raw_request(raw), "month")

    def test_unknown_currency(self):
        raw = {"month": "2026-03", "currency": "GBX", "transactions": []}
        assert "currency_unknown" in _codes(validate_raw_request(raw), "currency")

    def test_transactions_not_a_list(self):
        raw = {"month": "2026-03", "currency": "GBP", "transactions": "not-a-list"}
        assert "transactions_not_a_list" in _codes(validate_raw_request(raw), "transactions")

    def test_transactions_missing_entirely(self):
        raw = {"month": "2026-03", "currency": "GBP"}
        assert "transactions_not_a_list" in _codes(validate_raw_request(raw), "transactions")

    def test_valid_request_produces_no_violations(self):
        raw = {"month": "2026-03", "currency": "GBP", "transactions": []}
        assert validate_raw_request(raw) == []


class TestMonthNonStringValues:
    def test_month_as_integer_rejected(self):
        raw = {"month": 202603, "currency": "GBP", "transactions": []}
        assert "month_malformed" in _codes(validate_raw_request(raw), "month")

    def test_month_missing_rejected(self):
        raw = {"currency": "GBP", "transactions": []}
        assert "month_malformed" in _codes(validate_raw_request(raw), "month")
