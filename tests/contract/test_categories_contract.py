def test_categories_endpoint_shape(client):
    resp = client.get("/v1/categories")
    assert resp.status_code == 200
    body = resp.json()
    assert "categories" in body
    assert isinstance(body["categories"], list)
    assert len(body["categories"]) > 0
    for entry in body["categories"]:
        assert set(entry.keys()) == {"name", "kind"}
        assert entry["kind"] in ("expense", "income")


def test_categories_endpoint_includes_known_values(client):
    resp = client.get("/v1/categories")
    names = {c["name"] for c in resp.json()["categories"]}
    assert "groceries" in names
    assert "salary" in names


def test_categories_endpoint_requires_no_auth(client):
    resp = client.get("/v1/categories")
    assert resp.status_code == 200
