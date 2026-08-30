def test_over_cap_request_rejected_with_413(authenticated_client):
    txns = [
        {"date": "2026-03-01", "description": "x", "amount": "1.00", "category": "dining", "direction": "debit"}
    ] * 10001
    resp = authenticated_client.post(
        "/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": txns}
    )
    assert resp.status_code == 413
    message = resp.json()["error"]["message"]
    assert "10000" in message or "10,000" in message
    assert "10001" in message


def test_at_cap_request_not_rejected_for_size(authenticated_client):
    txns = [
        {"date": "2026-03-01", "description": "x", "amount": "1.00", "category": "dining", "direction": "debit"}
    ] * 10000
    resp = authenticated_client.post(
        "/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": txns}
    )
    assert resp.status_code != 413
