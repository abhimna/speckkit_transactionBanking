"""SC-008 at whole-suite scope: run realistic scenarios and assert nothing sensitive leaks."""

import json

SENSITIVE_STRINGS = ["Corner Shop", "Pizza night", "3200.00", "1875.40", "Coffee and lunch"]

REQUEST = {
    "month": "2026-03",
    "currency": "GBP",
    "transactions": [
        {"date": "2026-03-01", "description": "Corner Shop", "amount": "42.10", "category": "groceries", "direction": "debit"},
        {"date": "2026-03-02", "description": "Pizza night", "amount": "28.50", "category": "dining", "direction": "debit"},
        {"date": "2026-03-03", "description": "Coffee and lunch", "amount": "3200.00", "category": "salary", "direction": "credit"},
    ],
}


def test_no_sensitive_data_in_logs_across_success_and_failure_paths(authenticated_client, capsys):
    authenticated_client.post("/v1/summaries/monthly", json=REQUEST)
    authenticated_client.post(
        "/v1/summaries/monthly",
        json={"month": "bad", "currency": "GBP", "transactions": [{"description": "Coffee and lunch", "amount": "1875.40"}]},
    )
    captured = capsys.readouterr()
    for sensitive in SENSITIVE_STRINGS:
        assert sensitive not in captured.err, f"'{sensitive}' leaked into logs"

    log_lines = [json.loads(ln) for ln in captured.err.splitlines() if ln.strip().startswith("{")]
    assert log_lines
    for line in log_lines:
        assert "correlation_id" in line
