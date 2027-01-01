from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app import VERSION
from app.config import Settings
from app.db import database_engine, ready
from app.main import create_app


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "private.sqlite"))
    monkeypatch.setenv("APP_ENV", "development")
    return Settings()


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(create_app(settings)) as client:
        yield client


def test_startup(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").json()["info"]["version"] == VERSION


def test_health(client: TestClient) -> None:
    one = client.get("/api/v1/health")
    assert one.json() == {"status": "running"}
    assert one.headers["x-request-id"] != client.get("/api/v1/health").headers["x-request-id"]


def test_ready(client: TestClient) -> None:
    assert client.get("/api/v1/ready").json() == {"status": "ready"}


def test_failure(settings: Settings) -> None:
    settings.database_path = settings.database / "missing" / "db"
    with TestClient(create_app(settings)) as c:
        assert c.get("/api/v1/health").status_code == 200
        response = c.get("/api/v1/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}
        status = c.get("/api/v1/system/status")
        assert status.json()["database"] == "unavailable"
        assert "private" not in status.text


def test_version(client: TestClient) -> None:
    assert client.get("/api/v1/version").json() == {"version": VERSION}


def test_status(client: TestClient) -> None:
    body = client.get("/api/v1/system/status").json()
    assert datetime.fromisoformat(body.pop("timestamp")).utcoffset() == timedelta()
    assert body == dict(backend="available", database="ready", phase=13, version=VERSION)


@pytest.mark.parametrize("origin", ["https://example.org", "http://localhost:99999", "*"])
def test_config(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(frontend_origin=origin)


def test_errors(client: TestClient) -> None:
    assert client.get("/private-secret").json() == {"error": "Not found"}
    assert client.post("/api/v1/health").status_code == 405


def test_internal(settings: Settings) -> None:
    app = create_app(settings)

    @app.get("/broken")
    def broken() -> None:
        raise RuntimeError("sensitive")

    with TestClient(app) as c:
        response = c.get("/broken")
        assert response.status_code == 500
        assert "sensitive" not in response.text


def test_cors(client: TestClient, settings: Settings) -> None:
    for origin in [settings.frontend_origin, "https://example.org"]:
        r = client.get("/api/v1/health", headers={"Origin": origin})
        assert (r.headers.get("access-control-allow-origin") == origin) == (
            origin == settings.frontend_origin
        )


def test_migrate_twice(settings: Settings) -> None:
    engine = database_engine(settings.database)
    assert not ready(engine)
    for _ in range(2):
        command.upgrade(Config("alembic.ini"), "head")
        assert ready(engine)
        assert set(inspect(engine).get_table_names()) == {
            "alembic_version",
            "simulations",
            "simulation_resources",
            "simulation_snapshots",
            "simulation_operations",
            "agent_runs",
            "agent_steps",
            "security_decisions",
            "security_audit",
            "experiments",
            "experiment_trials",
            "security_events",
            "alerts",
            "incidents",
            "investigation_notes",
            "forest_models",
            "forest_evaluations",
            "detection_results",
            "benchmark_suites",
            "benchmark_attempts",
            "evidence_collections",
            "evidence_items",
            "custody_history",
            "investigation_messages",
        }
    engine.dispose()


def test_session(settings: Settings, client: TestClient) -> None:
    engine = database_engine(settings.database)
    with Session(engine) as session:
        assert session.scalar(text("PRAGMA foreign_keys")) == 1
        assert session.scalar(text("PRAGMA journal_mode")) == "wal"
        session.execute(text("DELETE FROM alembic_version"))
        session.rollback()
    assert ready(engine)
    engine.dispose()


def test_reject_foreign_host(client: TestClient) -> None:
    assert (
        client.get("/api/v1/system/status", headers={"host": "example.invalid"}).status_code == 400
    )
