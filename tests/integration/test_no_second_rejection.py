"""SC-004 directly: correct every violation reported on the first try, and the retry succeeds."""


def test_correcting_every_reported_violation_succeeds_on_first_retry(authenticated_client):
    broken = {
        "month": "2026-03",
        "currency": "GBX",
        "transactions": [
            {"date": "2026-03-04", "description": "Fuel", "amount": "-42.10", "category": "petrol", "direction": "debit"},
            {"date": "2026-02-30", "description": "Broken date", "amount": "10.00", "category": "dining", "direction": "debit"},
        ],
    }
    first = authenticated_client.post("/v1/summaries/monthly", json=broken)
    assert first.status_code == 422
    details = first.json()["error"]["details"]

    fixed = {
        "month": "2026-03",
        "currency": "GBP",
        "transactions": [
            {"date": "2026-03-04", "description": "Fuel", "amount": "42.10", "category": "transport", "direction": "debit"},
            {"date": "2026-03-05", "description": "Fixed date", "amount": "10.00", "category": "dining", "direction": "debit"},
        ],
    }
    second = authenticated_client.post("/v1/summaries/monthly", json=fixed)
    assert second.status_code == 200, (
        f"retry after fixing all {len(details)} reported violations should succeed, got {second.json()}"
    )
