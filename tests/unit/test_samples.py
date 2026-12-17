def _target(client, name="node-1", url="http://node-1:9100", interval=15):
    r = client.post(
        "/targets", json={"name": name, "url": url, "interval": interval}
    )
    assert r.status_code == 201
    return r.json()["id"]


def test_write_sample_and_query(client):
    tid = _target(client)
    r = client.post(
        "/metrics/%d" % tid,
        content="cpu_load 0.42\n",
        headers={"Content-Type": "text/plain"},
    )
    assert r.status_code == 202
    r = client.get(
        "/query", params={"expr": "cpu_load", "target": tid, "minutes": 60}
    )
    assert r.status_code == 200
    assert [p["value"] for p in r.json()["points"]] == [0.42]


def test_query_empty(client):
    tid = _target(client)
    r = client.get(
        "/query", params={"expr": "nope", "target": tid, "minutes": 5}
    )
    assert r.status_code == 200
    assert r.json()["points"] == []