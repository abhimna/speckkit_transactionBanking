GBP_REQUEST = {
    "month": "2026-03",
    "currency": "GBP",
    "transactions": [
        {"date": "2026-03-01", "description": "Salary", "amount": "3200.00", "category": "salary", "direction": "credit"},
        {"date": "2026-03-02", "description": "Rent", "amount": "1150.00", "category": "housing", "direction": "debit"},
        {"date": "2026-03-04", "description": "Corner Shop", "amount": "42.10", "category": "groceries", "direction": "debit"},
        {"date": "2026-03-07", "description": "Pizza", "amount": "28.50", "category": "dining", "direction": "debit"},
    ],
}


def test_category_totals_and_headline_figures(authenticated_client):
    resp = authenticated_client.post("/v1/summaries/monthly", json=GBP_REQUEST)
    assert resp.status_code == 200
    body = resp.json()
    assert body["totals"]["income"] == "3200.00"
    assert body["totals"]["expenses"] == "1220.60"
    assert body["totals"]["net"] == "1979.40"
    assert body["totals"]["transaction_count"] == 4
    assert [c["category"] for c in body["categories"]] == ["housing", "groceries", "dining"]


def test_duplicate_looking_transactions_both_counted(authenticated_client):
    req = {
        "month": "2026-03",
        "currency": "GBP",
        "transactions": [
            {"date": "2026-03-01", "description": "Coffee", "amount": "3.50", "category": "dining", "direction": "debit"},
            {"date": "2026-03-01", "description": "Coffee", "amount": "3.50", "category": "dining", "direction": "debit"},
        ],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    body = resp.json()
    assert body["totals"]["transaction_count"] == 2
    assert body["totals"]["expenses"] == "7.00"


def test_income_only_month(authenticated_client):
    req = {
        "month": "2026-03", "currency": "GBP",
        "transactions": [{"date": "2026-03-01", "description": "Salary", "amount": "2000.00", "category": "salary", "direction": "credit"}],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    body = resp.json()
    assert body["categories"] == []
    assert body["totals"]["expenses"] == "0.00"
    assert body["totals"]["income"] == "2000.00"


def test_empty_month_returns_zeroed_summary_not_error(authenticated_client):
    resp = authenticated_client.post(
        "/v1/summaries/monthly", json={"month": "2026-03", "currency": "GBP", "transactions": []}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["totals"] == {"income": "0.00", "expenses": "0.00", "net": "0.00", "transaction_count": 0}


def test_every_category_total_has_share(authenticated_client):
    resp = authenticated_client.post("/v1/summaries/monthly", json=GBP_REQUEST)
    body = resp.json()
    for row in body["categories"]:
        assert row["share_of_spending"]
