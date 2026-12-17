def test_rule_validation_error(client):
    r = client.post(
        "/rules",
        json={
            "name": "high cpu",
            "expr": "cpu_load > 0.8",
            "window": 0,
            "severity": "warning",
        },
    )
    assert r.status_code == 422


def test_rule_create_and_alerts(client):
    r = client.post(
        "/rules",
        json={
            "name": "high cpu",
            "expr": "cpu_load > 0.8",
            "window": 300,
            "severity": "warning",
        },
    )
    assert r.status_code == 201
    rule_id = r.json()["id"]
    assert client.get("/rules/%d/alerts" % rule_id).status_code == 200
    assert client.get("/rules/999/alerts").status_code == 404