"""Suite-wide sweep: every monetary field in every response scenario is a JSON string,
never a number (constitution Principle III) — see research R2 for why this matters."""

import json

SCENARIOS = [
    {"month": "2026-03", "currency": "GBP", "transactions": []},
    {
        "month": "2026-03",
        "currency": "GBP",
        "transactions": [
            {"date": "2026-03-01", "description": "Salary", "amount": "3200.00", "category": "salary", "direction": "credit"},
            {"date": "2026-03-02", "description": "Rent", "amount": "1150.00", "category": "housing", "direction": "debit"},
        ],
    },
    {
        "month": "2026-03",
        "currency": "JPY",
        "transactions": [
            {"date": "2026-03-01", "description": "Salary", "amount": "320000", "category": "salary", "direction": "credit"},
            {"date": "2026-03-02", "description": "Rent", "amount": "115000", "category": "housing", "direction": "debit"},
        ],
    },
]


def test_every_monetary_field_is_a_json_string(authenticated_client):
    for scenario in SCENARIOS:
        resp = authenticated_client.post("/v1/summaries/monthly", json=scenario)
        assert resp.status_code == 200
        parsed = json.loads(resp.text)
        for key in ("income", "expenses", "net"):
            assert isinstance(parsed["totals"][key], str)
        for row in parsed["categories"]:
            assert isinstance(row["total"], str)
            assert isinstance(row["share_of_spending"], str)
        saving = parsed["suggestion"]["estimated_monthly_saving"]
        if saving is not None:
            assert isinstance(saving, str)
