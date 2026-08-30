def test_multi_defect_request_reproduces_documented_example(authenticated_client):
    req = {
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
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    assert resp.status_code == 422
    codes = {(d["index"], d["code"]) for d in resp.json()["error"]["details"]}
    assert (None, "currency_unknown") in codes
    assert (2, "amount_not_positive") in codes
    assert (2, "category_unknown") in codes
    assert (3, "date_invalid") in codes
    assert (4, "direction_category_mismatch") in codes


def test_whole_request_rejected_when_any_transaction_invalid(authenticated_client):
    req = {
        "month": "2026-03",
        "currency": "GBP",
        "transactions": [
            {"date": "2026-03-01", "description": "Good", "amount": "10.00", "category": "dining", "direction": "debit"},
            {"date": "2026-03-02", "description": "Bad", "amount": "0", "category": "dining", "direction": "debit"},
        ],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    assert resp.status_code == 422
    assert "totals" not in resp.json()


def test_malformed_month_rejected(authenticated_client):
    resp = authenticated_client.post(
        "/v1/summaries/monthly", json={"month": "March", "currency": "GBP", "transactions": []}
    )
    assert resp.status_code == 422
    assert any(d["field"] == "month" for d in resp.json()["error"]["details"])


def test_zero_amount_error_mentions_direction(authenticated_client):
    req = {
        "month": "2026-03", "currency": "GBP",
        "transactions": [{"date": "2026-03-01", "description": "x", "amount": "0", "category": "dining", "direction": "debit"}],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    detail = next(d for d in resp.json()["error"]["details"] if d["field"] == "amount")
    assert "direction" in detail["message"].lower()


def test_unknown_category_error_names_the_value(authenticated_client):
    req = {
        "month": "2026-03", "currency": "GBP",
        "transactions": [{"date": "2026-03-01", "description": "x", "amount": "10.00", "category": "petrol", "direction": "debit"}],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    detail = next(d for d in resp.json()["error"]["details"] if d["field"] == "category")
    assert "petrol" in detail["message"]


def test_direction_category_mismatch_rejected(authenticated_client):
    req = {
        "month": "2026-03", "currency": "GBP",
        "transactions": [{"date": "2026-03-01", "description": "x", "amount": "10.00", "category": "salary", "direction": "debit"}],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    assert resp.status_code == 422
    assert any(d["code"] == "direction_category_mismatch" for d in resp.json()["error"]["details"])


def test_uniform_error_envelope_across_rejection_types(client, authenticated_client):
    r1 = client.post("/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": []})
    r2 = authenticated_client.post("/v1/summaries/monthly", json={"month": "bad", "currency": "GBP", "transactions": []})
    assert set(r1.json().keys()) == set(r2.json().keys()) == {"error"}
