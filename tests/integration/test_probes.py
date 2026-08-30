def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_ready_reports_not_ready_without_verifier(client):
    resp = client.get("/ready")
    assert resp.status_code == 503


def test_ready_reports_ready_with_verifier(monkeypatch):

    monkeypatch.setenv("AUTH_VERIFIER", "dev-static")
    from fastapi.testclient import TestClient

    from transaction_summary.api.app import create_app

    app = create_app()
    client = TestClient(app)
    resp = client.get("/ready")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ready"}
