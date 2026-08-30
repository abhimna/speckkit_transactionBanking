def test_out_of_month_transactions_are_included(authenticated_client):
    req = {
        "month": "2026-03",
        "currency": "GBP",
        "transactions": [
            {"date": "2026-04-11", "description": "April groceries", "amount": "50.00", "category": "groceries", "direction": "debit"},
        ],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    assert resp.status_code == 200
    body = resp.json()
    assert body["month"] == "2026-03"
    assert body["totals"]["expenses"] == "50.00"
    assert body["totals"]["transaction_count"] == 1


def test_transaction_count_always_equals_submitted_count(authenticated_client):
    req = {
        "month": "2026-01",
        "currency": "GBP",
        "transactions": [
            {"date": "2025-12-25", "description": "before", "amount": "10.00", "category": "shopping", "direction": "debit"},
            {"date": "2026-01-15", "description": "during", "amount": "20.00", "category": "shopping", "direction": "debit"},
            {"date": "2026-02-01", "description": "after", "amount": "30.00", "category": "shopping", "direction": "debit"},
        ],
    }
    resp = authenticated_client.post("/v1/summaries/monthly", json=req)
    body = resp.json()
    assert body["totals"]["transaction_count"] == 3
    assert body["totals"]["expenses"] == "60.00"
