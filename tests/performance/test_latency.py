"""SC-005: p95 under one second for requests up to 500 transactions.

Aggregation is O(n) with no I/O, so this is a generous budget check, not a tight benchmark.
"""

import time

import pytest

_TRANSACTION = {
    "date": "2026-03-15",
    "description": "Recurring purchase",
    "amount": "12.50",
    "category": "dining",
    "direction": "debit",
}


@pytest.mark.performance
def test_p95_latency_under_one_second_for_500_transactions(authenticated_client):
    request = {"month": "2026-03", "currency": "GBP", "transactions": [_TRANSACTION] * 500}
    durations = []
    for _ in range(20):
        start = time.perf_counter()
        resp = authenticated_client.post("/v1/summaries/monthly", json=request)
        durations.append(time.perf_counter() - start)
        assert resp.status_code == 200

    durations.sort()
    p95_index = int(len(durations) * 0.95)
    p95 = durations[min(p95_index, len(durations) - 1)]
    assert p95 < 1.0, f"p95 latency {p95:.3f}s exceeds the 1s budget (SC-005)"
