def test_metrics_endpoint_exposes_counters(client):
    client.get("/health")
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert 'route="/health"' in body
