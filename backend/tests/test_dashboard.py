from fastapi.testclient import TestClient
from test_experiments import research as research
from test_experiments import run


def test_overview(research: TestClient) -> None:
    client = research
    root = "/api/v1/overview"
    assert client.get(root).json()["counts"]["events"] == 0
    run(client, 24)
    d = client.get(root).json()
    assert sum(d["severity"].values()) == d["counts"]["alerts"] > 0
    assert d["recent"] and d["trials"][0]["label"] == "SCN-024"
    assert sum(d["series"]["fixture"]) > 0
    assert not client.get(root + "?mode=local").json()["series"]
    assert client.get(root + "?mode=endpoint").status_code == 422

    assert client.get(root + "?span=day").json()["seconds"] == 3600
    assert client.get(root + "?span=week").json()["seconds"] == 25200
    assert client.get(root + "?span=invalid").status_code == 422
    assert client.get("/api/v1/events?mode=fixture").json()
    assert client.get("/api/v1/events?mode=local").json() == []
    assert client.get("/api/v1/events?mode=endpoint").status_code == 422
