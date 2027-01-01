import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def viewer() -> TestClient:
    spec = importlib.util.spec_from_file_location(
        "standalone", Path(__file__).resolve().parents[2] / "demo" / "viewer.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return TestClient(module.create())


def test_demo_read_only(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    db = tmp_path / "forbidden.sqlite"
    monkeypatch.setenv("DATABASE_PATH", str(db))
    monkeypatch.setenv("SHIELD", "invalid")
    with viewer() as c:
        r = c.get("/sample.json")
        assert r.json()["origin"] == "Recorded synthetic fixtures"
        assert r.json()["cases"][0]["review"]["model"]
        assert "connect-src 'self'" in r.headers["content-security-policy"]
        assert c.get("/report.json").content == r.content
        for path in (
            "agent/status",
            "investigator",
            "ml/training",
            "simulations",
            "benchmarks",
            "endpoint",
            "evidence",
            "events",
            "protection/status",
            "system/status",
            "overview",
        ):
            assert c.get("/api/v1/" + path).status_code == 404
            assert c.post("/api/v1/" + path).status_code == 405
        for path in (
            "/openapi.json",
            "/docs",
            "/data/aegis.sqlite",
            "/.env",
            "/viewer.py",
            "/events/live",
        ):
            assert c.get(path).status_code == 404
        assert c.get("/sample.json?mode=local").status_code == 405
        assert c.put("/report.json").status_code == 405
        assert not db.exists()


def test_demo_projection() -> None:
    with viewer() as c:
        r = c.get("/sample.json")
        assert not any(
            token in r.text.lower()
            for token in (
                "localhost",
                "users\\",
                "password",
                "token",
                "secret",
                "endpoint",
                "credential",
                "commandline",
                "http://",
                "https://",
            )
        )
        for item in r.json()["cases"]:
            assert 0 < len(item["events"]) <= 30
            for event in item["events"]:
                assert set(event) <= set(
                    "time kind cursor decision outcome action reason level key detector severity status rules evidence".split()
                )
