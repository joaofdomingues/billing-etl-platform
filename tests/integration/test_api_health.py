def test_health_endpoint(client) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"healthy", "degraded"}
    assert payload["service"] == "billing-etl-platform"
    assert "timestamp" in payload


def test_list_etl_pipelines(client) -> None:
    response = client.get("/api/v1/etl/pipelines")
    assert response.status_code == 200
    pipelines = response.json()["pipelines"]
    assert "customers" in pipelines
    assert "transactions" in pipelines
