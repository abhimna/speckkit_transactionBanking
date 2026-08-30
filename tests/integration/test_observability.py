import json


def test_correlation_id_echoed_when_supplied(authenticated_client):
    resp = authenticated_client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
        headers={"X-Correlation-Id": "test-corr-123"},
    )
    assert resp.headers["X-Correlation-Id"] == "test-corr-123"


def test_correlation_id_generated_when_absent(authenticated_client):
    resp = authenticated_client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
    )
    assert resp.headers["X-Correlation-Id"]


def test_correlation_id_present_on_error_response(client):
    resp = client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["correlation_id"] == resp.headers["X-Correlation-Id"]


def test_logs_carry_correlation_id(authenticated_client, capsys):
    authenticated_client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
        headers={"X-Correlation-Id": "log-test-456"},
    )
    captured = capsys.readouterr()
    log_lines = [ln for ln in captured.err.splitlines() if ln.strip().startswith("{")]
    assert log_lines, "expected at least one JSON log line on stderr"
    assert any(json.loads(ln).get("correlation_id") == "log-test-456" for ln in log_lines)
