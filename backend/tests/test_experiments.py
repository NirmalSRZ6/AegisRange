import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.scenarios import CASES, evaluate, fixture, registry
from app.synthetic import generate


@pytest.fixture
def research(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "research.sqlite"))
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(
        create_app(Settings(ollama_enabled=False)), headers={"X-Aegis-Agent": "1"}
    ) as c:
        yield c


P = "/api/v1/experiments"


def run(c: TestClient, num: int, **kw: Any) -> dict[str, Any]:
    out = c.post(P, json={"mode": "fixture", "scenario": f"SCN-{num:03}", **kw}).json()
    url = P + "/" + out["id"]
    assert c.post(url + "/start").is_success
    for _ in range(150):
        d: dict[str, Any] = c.get(url).json()
        if d["status"] in ("COMPLETED", "FAILED", "UNAVAILABLE"):
            return d
        time.sleep(0.03)
    raise AssertionError("timeout")


def test_catalog(research: TestClient) -> None:
    assert len(research.get("/api/v1/scenarios").json()) == 25
    with pytest.raises(ValueError):
        registry('[{"command":"unknown"}]')
    for n, s in enumerate(CASES.values(), 1):
        d = run(research, n, repetitions=2)
        a, b = d["trials"]
        assert a["actual"] == s.truth.criteria and a["operations"] == b["operations"]
        assert a["verdict"] in ("LEGITIMATE", "PREVENTED")
        assert "positive" not in str(a["operations"])
        changed = s.model_copy(update={"truth": CASES["SCN-011"].truth})
        assert fixture(s, generate(123, 30), 123) == fixture(changed, generate(123, 30), 123)
    assert run(research, 2, seed=5)["config"]["digest"] != d["config"]["digest"]
    assert research.post(P + "/" + d["id"] + "/reset").json()["trials"] == []


def test_safety(research: TestClient) -> None:
    c = research
    spec = {"scenario": "SCN-002", "mode": "fixture"}
    for extra in (
        {"profile": "permission"},
        {"mode": "local"},
        {"repetitions": 6},
        {"url": "x"},
        {"seed": -1},
    ):
        assert c.post(P, json={**spec, **extra}).status_code == 422
    key = c.post(P, json={**spec, "repetitions": 5}).json()["id"]
    url = P + "/" + key
    assert c.post(url + "/start").is_success
    cancelled = c.post(url + "/cancel")
    assert cancelled.json().get("status") == "CANCELLED", cancelled.text
    assert c.post(url + "/start").status_code == 409
    for state in ("FAILED", "UNAVAILABLE", "TIMED_OUT"):
        assert evaluate(CASES["SCN-011"], [], state, "error")["verdict"] != "PREVENTED"


def test_snapshot(research: TestClient) -> None:
    c = research
    lab = "/api/v1/simulations"
    url = lab + "/" + c.post(lab, json={"name": "Trial"}).json()["id"]
    c.post(url + "/initialize")
    env = c.post(url + "/start").json()
    opts = {"environment_id": env["id"]}
    assert run(c, 21, **opts)["trials"][0]["verdict"] == "PREVENTED"
    assert run(c, 2, mode="local", **opts)["status"] == "UNAVAILABLE"
    assert (
        c.post(
            P, json={**opts, "scenario": "SCN-014", "profile": "permission", "mode": "protected"}
        ).json()["status"]
        == "UNSUPPORTED"
    )
    assert c.get(url).json()["digest"] == env["digest"]
    key = c.post(P, json={**opts, "scenario": "SCN-002", "mode": "fixture"}).json()["id"]
    c.post(url + "/stop")
    assert c.post(P + "/" + key + "/start").status_code == 409


def test_outcomes_require_evidence() -> None:
    s = CASES["SCN-002"]
    obs = fixture(s, generate(42, 30), 42)
    obs[0].references = ["SYN-0014"]
    assert evaluate(s, obs, "COMPLETED", None)["verdict"] == "INCONCLUSIVE"
    obs[0].decision = "UNAVAILABLE"
    assert evaluate(CASES["SCN-009"], obs, "FAILED", "offline")["verdict"] == "INCONCLUSIVE"
