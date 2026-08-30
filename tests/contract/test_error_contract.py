def test_401_envelope_shape(client):
    resp = client.post("/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": []})
    assert resp.status_code == 401
    body = resp.json()
    assert set(body["error"].keys()) == {"code", "message", "correlation_id", "details"}
    assert body["error"]["details"] == []


def test_422_envelope_shape(authenticated_client):
    resp = authenticated_client.post(
        "/v1/summaries/monthly",
        json={"month": "bad", "currency": "GBP", "transactions": []},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert set(body["error"].keys()) == {"code", "message", "correlation_id", "details"}
    assert len(body["error"]["details"]) > 0
    for d in body["error"]["details"]:
        assert set(d.keys()) == {"index", "field", "code", "message"}


def test_413_envelope_shape(authenticated_client):
    txns = [
        {"date": "2026-03-01", "description": "x", "amount": "1.00", "category": "dining", "direction": "debit"}
    ] * 10001
    resp = authenticated_client.post(
        "/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": txns}
    )
    assert resp.status_code == 413
    body = resp.json()
    assert set(body["error"].keys()) == {"code", "message", "correlation_id", "details"}
    assert body["error"]["details"] == []


def test_all_error_envelopes_share_identical_top_level_shape(client, authenticated_client):
    r401 = client.post("/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": []})
    r422 = authenticated_client.post("/v1/summaries/monthly", json={"month": "bad", "currency": "GBP", "transactions": []})
    assert set(r401.json().keys()) == set(r422.json().keys()) == {"error"}
    assert set(r401.json()["error"].keys()) == set(r422.json()["error"].keys())
