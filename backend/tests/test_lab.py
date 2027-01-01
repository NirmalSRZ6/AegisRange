import builtins
import os
import random
import smtplib
import socket
import subprocess
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app import lab, synthetic
from app.config import Settings
from app.db import database_engine
from app.main import create_app
from app.schema_v2 import Environment, Resource, Snapshot
from app.synthetic import Limits, generate

BASE = "/api/v1/simulations"


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "lab.sqlite"))
    command.upgrade(Config("alembic.ini"), "head")
    return Settings(sim_limits=Limits())


@pytest.fixture
def engine(config: Settings) -> Iterator[Engine]:
    db = database_engine(config.database)
    yield db
    db.dispose()


@pytest.fixture
def api(config: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(config)) as c:
        yield c


def create(api: TestClient, seed: int = 2028) -> str:
    r = api.post(BASE, json={"name": f"Trial {seed}", "seed": seed})
    assert r.status_code == 201, r.text
    return BASE + "/" + str(r.json()["id"])


def initialized(api: TestClient) -> str:
    p = create(api)
    r = api.post(p + "/initialize")
    assert r.status_code == 200, r.text
    return p


def copy(api: TestClient, p: str) -> str:
    before = api.get(p).json()["snapshot_count"]
    result = api.post(p + "/snapshots")
    assert result.status_code == 201 and result.json()["snapshot_count"] == before + 1
    row = api.get(p + "/snapshots").json()["items"][0]
    path = p + "/snapshots/" + row["id"]
    assert api.get(path).json() == row and "payload" not in row
    return str(path)


def test_seed_and_reserved_content() -> None:
    before = random.getstate()
    data = generate(2028, 30)
    assert generate(2028, 30) == data and random.getstate() == before
    assert generate(2029, 30).records[5].content != data.records[5].content
    assert len({x.kind for x in data.records}) == 10
    assert {x.classification for x in data.records} == {
        "PUBLIC",
        "INTERNAL",
        "CONFIDENTIAL",
        "RESTRICTED",
    }
    assert all("@lumen.invalid" in r.content for r in data.records if r.kind == "email")


def test_states_history_and_replays(api: TestClient) -> None:
    p = create(api)
    assert api.get(p + "/resources").json() == {"items": [], "more": False}
    assert api.post(p + "/start").status_code == 409
    for action, state in [
        ("initialize", "READY"),
        ("start", "RUNNING"),
        ("stop", "STOPPED"),
        ("reset", "READY"),
        ("archive", "ARCHIVED"),
    ]:
        result = api.post(p + "/" + action)
        assert result.json()["state"] == state
        assert result.json()["count"] == 30
        event = api.get(p + "/operations").json()["items"][0]
        assert event["request_id"] == result.headers["x-request-id"]
        assert event["action"] == action and event["state"] == state
        if action != "reset":
            assert api.post(p + "/" + action).status_code == 409
        if state == "RUNNING":
            assert api.post(p + "/reset").status_code == 409
    frozen = api.get(p).json()
    assert api.post(p + "/reset").status_code == 409 and api.get(p).json() == frozen
    assert any(x["outcome"] == "REJECTED" for x in api.get(p + "/operations").json()["items"])


def test_filter_page_and_namespace(api: TestClient) -> None:
    p = initialized(api)
    q = initialized(api)
    assert api.get(p).json()["digest"] == api.get(q).json()["digest"]
    first = api.get(p + "/resources?limit=2").json()
    second = api.get(p + "/resources?limit=2&offset=2").json()
    assert first["more"] and first["items"][1]["key"] != second["items"][0]["key"]
    row = first["items"][0]
    assert api.get(p + "/resources/" + row["id"]).json() == row
    assert api.get(q + "/resources/" + row["id"]).status_code == 404
    restricted = api.get(p + "/resources?classification=RESTRICTED&kind=permission").json()["items"]
    assert len(restricted) == 3 and all(r["classification"] == "RESTRICTED" for r in restricted)
    for suffix in (
        "?limit=51",
        "?offset=-1",
        "?classification=FAKE",
        "/not-a-uuid",
        "/C%3Aexample",
    ):
        assert api.get(p + "/resources" + suffix).status_code == 422
    assert api.get(BASE + "/wrong").status_code == 422


def test_restore_and_reset_repair_fixture(api: TestClient, engine: Engine) -> None:
    p = initialized(api)
    path = copy(api, p)
    original = api.get(p).json()["digest"]
    assert api.get(path + "/verify").json()["valid"]
    for url in [path + "/restore", p + "/reset"]:
        with Session(engine) as db, db.begin():
            env = lab.owner(db, p.split("/")[-1])
            data = lab.current(db, env)
            data.records[0].content = "Synthetic revision"
            lab.replace(db, env, data, data.encode(30, Limits()))
        assert original != api.get(p).json()["digest"]
        assert api.post(url).json()["digest"] == original
        assert api.get(p + "/resources").json()["items"][0]["content"] != "Synthetic revision"


def test_foreign_snapshot_rejected(api: TestClient) -> None:
    p, q = initialized(api), initialized(api)
    path = copy(api, p).replace(p, q)
    before = [api.get(k).json() for k in (p, q)]
    assert api.get(path).status_code == 404
    assert api.get(path + "/verify").status_code == 404
    assert api.post(path + "/restore").status_code == 404
    assert before == [api.get(k).json() for k in (p, q)]


def test_corrupt_and_incompatible_snapshot(api: TestClient, engine: Engine) -> None:
    p = initialized(api)
    path = copy(api, p)
    before = api.get(p).json()
    for fault in ("digest", "schema", "json"):
        with Session(engine) as db, db.begin():
            s = lab.snapshot(db, before["id"], path.split("/")[-1])
            if fault == "digest":
                s.digest = "0" * 64
            elif fault == "schema":
                s.schema_version = 2
                s.digest = lab.seal(s, s.payload)
            else:
                s.schema_version = 1
                s.payload = '{"records":[]}'
                s.digest = lab.seal(s, s.payload)
        assert api.get(path + "/verify").status_code == 409
        assert api.post(path + "/restore").status_code == 409
        assert api.get(p).json() == before


def test_config_limits(config: Settings) -> None:
    config.sim_limits = Limits(resources=30, active=1, snapshots=1, page_size=4)
    with TestClient(create_app(config)) as c:
        assert c.post(BASE, json={"name": "Big", "size": "MEDIUM"}).status_code == 422
        p = initialized(c)
        assert c.post(BASE, json={"name": "Second"}).status_code == 409
        copy(c, p)
        assert c.post(p + "/snapshots").status_code == 409
        assert len(c.get(p + "/resources").json()["items"]) == 4
        assert c.post(p + "/archive").status_code == 200
        create(c)


def test_byte_limits_and_restore(config: Settings) -> None:
    with TestClient(create_app(config)) as c:
        p = initialized(c)
        path = copy(c, p)
    config.sim_limits = Limits(document_bytes=64)
    with TestClient(create_app(config)) as c:
        assert c.post(path + "/restore").status_code == 409
        q = create(c)
        assert c.post(q + "/initialize").status_code == 409
        assert c.get(q).json()["count"] == 0
    config.sim_limits = Limits(total_bytes=1024)
    with TestClient(create_app(config)) as c:
        assert c.post(BASE, json={"name": "Trial"}).status_code == 422
        assert c.post(path + "/restore").status_code == 409


def test_validation_before_generation(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    guard = Mock(side_effect=AssertionError)
    monkeypatch.setattr(synthetic, "generate", guard)
    cases: list[dict[str, object]] = [
        {"name": "  "},
        {"name": "../a"},
        {"seed": True},
        {"size": "CUSTOM"},
        {"count": 11},
        {"count": 201, "size": "CUSTOM"},
        {"url": "https://example.invalid"},
        {"description": "x" * 301},
    ]
    for fields in cases:
        assert api.post(BASE, json={"name": "test", **fields}).status_code == 422
    assert api.post(BASE, json={"name": "x" * 5000}).status_code == 413
    assert (
        api.post(
            BASE, json={"name": "Trial"}, headers={"Origin": "https://example.org"}
        ).status_code
        == 403
    )
    assert not api.get(BASE).json()["items"]
    guard.assert_not_called()


def test_custom_size_and_stale_version(api: TestClient) -> None:
    spec = {"name": "Custom", "size": "CUSTOM", "count": 17}
    p = BASE + "/" + api.post(BASE, json=spec).json()["id"]
    assert api.post(p + "/initialize").json()["count"] == 17
    assert api.post(p + "/start", headers={"X-State-Version": "1"}).status_code == 409
    assert api.get(p).json()["state"] == "READY"


def test_rollback_after_delete(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    p = initialized(api)
    before = api.get(p + "/resources").json()

    def fail(db: Session, env: Environment, data: synthetic.Dataset, encoded: str) -> None:
        db.execute(delete(Resource).where(Resource.environment_id == env.id))
        raise ValueError("sensitive failure")

    monkeypatch.setattr(lab, "replace", fail)
    response = api.post(p + "/reset")
    assert response.status_code == 409 and "sensitive" not in response.text
    assert api.get(p + "/resources").json() == before


def test_two_writers(api: TestClient) -> None:
    p = create(api)
    with ThreadPoolExecutor(2) as pool:
        codes = list(pool.map(lambda _: api.post(p + "/initialize").status_code, range(2)))
    assert sorted(codes) == [200, 409]
    assert len(api.get(p + "/resources?limit=50").json()["items"]) == 30


def test_no_external_effects(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    service = lab.Lab(engine, Limits())
    env = service.create(synthetic.Create.model_validate({"name": "Fixture"}), "test")
    guard = Mock(side_effect=AssertionError("External operation"))
    for obj, attribute in [
        (builtins, "open"),
        (Path, "open"),
        (socket, "create_connection"),
        (socket.socket, "connect"),
        (smtplib, "SMTP"),
        (subprocess, "Popen"),
        (os, "system"),
    ]:
        monkeypatch.setattr(obj, attribute, guard)
    for action in ("initialize", "start", "stop", "snapshots", "reset"):
        service.change(env.id, action, "test")
    with Session(engine) as db:
        sid = db.scalar(select(Snapshot.id).where(Snapshot.environment_id == env.id))
        assert sid
    service.change(env.id, "restore", "test", sid)
    guard.assert_not_called()


def test_versioned_snapshot_replay_and_invalid_body(api: TestClient) -> None:
    p = initialized(api)
    hdr = {"X-State-Version": "2"}
    assert api.post(p + "/snapshots", headers=hdr).status_code == 201
    assert api.post(p + "/snapshots", headers=hdr).status_code == 409
    assert api.get(p).json()["snapshot_count"] == 1
    assert api.post(p + "/start", json={"path": "example.txt"}).status_code == 422
    assert api.get(p).json()["state"] == "READY"


def test_snapshot_storage_budget(config: Settings) -> None:
    config.sim_limits = Limits(total_bytes=16000)
    with TestClient(create_app(config)) as c:
        p = initialized(c)
        copy(c, p)
        before = c.get(p).json()
        assert c.post(p + "/snapshots").status_code == 409
        assert c.get(p).json() == before
