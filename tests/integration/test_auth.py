def test_summary_route_denies_when_no_verifier_configured(client):
    resp = client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
        headers={"Authorization": "Bearer anything"},
    )
    assert resp.status_code == 401


def test_summary_route_denies_missing_authorization_header(client):
    resp = client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
    )
    assert resp.status_code == 401


def test_error_envelope_shape_on_401(client):
    resp = client.post(
        "/v1/summaries/monthly",
        json={"month": "2026-03", "currency": "GBP", "transactions": []},
    )
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"]
    assert body["error"]["correlation_id"]
    assert body["error"]["details"] == []
