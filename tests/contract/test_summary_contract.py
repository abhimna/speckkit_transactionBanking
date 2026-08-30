import json

REQUEST = {
    "month": "2026-03",
    "currency": "GBP",
    "transactions": [
        {"date": "2026-03-01", "description": "Salary", "amount": "3200.00", "category": "salary", "direction": "credit"},
        {"date": "2026-03-02", "description": "Rent", "amount": "1150.00", "category": "housing", "direction": "debit"},
    ],
}


def test_response_shape(authenticated_client):
    resp = authenticated_client.post("/v1/summaries/monthly", json=REQUEST)
    assert resp.status_code == 200
    body = resp.json()
    assert set(body.keys()) == {"month", "currency", "totals", "categories", "narrative", "suggestion", "meta"}
    assert set(body["totals"].keys()) == {"income", "expenses", "net", "transaction_count"}
    assert set(body["meta"].keys()) == {"generator", "schema_version"}
    for row in body["categories"]:
        assert set(row.keys()) == {"category", "total", "share_of_spending"}
    assert set(body["suggestion"].keys()) == {"category", "message", "estimated_monthly_saving"}


def test_all_money_fields_are_json_strings_not_numbers(authenticated_client):
    resp = authenticated_client.post("/v1/summaries/monthly", json=REQUEST)
    raw_text = resp.text
    parsed = json.loads(raw_text)
    for key in ("income", "expenses", "net"):
        assert isinstance(parsed["totals"][key], str), f"{key} must be a JSON string"
    for row in parsed["categories"]:
        assert isinstance(row["total"], str)
    if parsed["suggestion"]["estimated_monthly_saving"] is not None:
        assert isinstance(parsed["suggestion"]["estimated_monthly_saving"], str)


def test_empty_transactions_still_returns_all_fields(authenticated_client):
    resp = authenticated_client.post(
        "/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": []}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["categories"] == []
    assert body["totals"]["transaction_count"] == 0
    assert body["narrative"]
    assert body["suggestion"]["category"] is None
    assert body["suggestion"]["estimated_monthly_saving"] is None
