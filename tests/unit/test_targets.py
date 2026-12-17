import pytest


def _target(client, name="node-1", url="http://node-1:9100", interval=15):
    r = client.post(
        "/targets", json={"name": name, "url": url, "interval": interval}
    )
    assert r.status_code == 201
    return r.json()["id"]


def test_create_target(client):
    r = client.post(
        "/targets",
        json={"name": "node-1", "url": "http://node-1:9100", "interval": 15},
    )
    assert r.status_code == 201
    assert r.json()["url"] == "http://node-1:9100"
    assert r.json()["interval"] == 15


def test_create_target_conflict(client):
    _target(client)
    r = client.post(
        "/targets",
        json={"name": "node-2", "url": "http://node-1:9100", "interval": 30},
    )
    assert r.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "node-1", "url": "http://node-1:9100", "interval": 14},
        {"name": "node-1", "url": "http://node-1:9100", "interval": 86401},
        {"name": "node-1", "url": "ftp://node-1:9100", "interval": 15},
    ],
)
def test_create_target_validation(client, payload):
    assert client.post("/targets", json=payload).status_code == 422


def test_get_target_404(client):
    assert client.get("/targets/999").status_code == 404


def test_delete_target(client):
    tid = _target(client)
    assert client.delete("/targets/%d" % tid).status_code == 204
    assert client.get("/targets/%d" % tid).status_code == 404