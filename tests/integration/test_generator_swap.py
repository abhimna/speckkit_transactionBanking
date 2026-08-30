"""Swapping generators must change only prose (FR-028). Every monetary figure and share must be
byte-identical — this is the rehearsal for dropping in an LLM summarizer later."""


from fastapi.testclient import TestClient

from transaction_summary.api import dependencies as auth_deps
from transaction_summary.api.app import create_app

REQUEST = {
    "month": "2026-03",
    "currency": "GBP",
    "transactions": [
        {"date": "2026-03-01", "description": "Salary", "amount": "3200.00", "category": "salary", "direction": "credit"},
        {"date": "2026-03-02", "description": "Rent", "amount": "1150.00", "category": "housing", "direction": "debit"},
        {"date": "2026-03-04", "description": "Dinner", "amount": "95.45", "category": "dining", "direction": "debit"},
    ],
}


def _client_with_generator(monkeypatch, name: str) -> TestClient:
    monkeypatch.setenv("SUMMARY_GENERATOR", name)
    app = create_app()
    app.dependency_overrides[auth_deps.require_auth] = lambda: None
    return TestClient(app)


def test_swap_changes_only_prose_and_meta(monkeypatch):
    deterministic_client = _client_with_generator(monkeypatch, "deterministic")
    resp1 = deterministic_client.post("/v1/summaries/monthly", json=REQUEST)
    body1 = resp1.json()

    null_client = _client_with_generator(monkeypatch, "null")
    resp2 = null_client.post("/v1/summaries/monthly", json=REQUEST)
    body2 = resp2.json()

    assert body1["totals"] == body2["totals"]
    assert body1["categories"] == body2["categories"]
    assert body1["month"] == body2["month"]
    assert body1["currency"] == body2["currency"]

    assert body1["narrative"] != body2["narrative"]
    assert body1["meta"]["generator"] == "deterministic"
    assert body2["meta"]["generator"] == "null"
