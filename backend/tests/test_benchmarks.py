import csv
import io
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_experiments import research as research

from app.bench_store import Attempt, Suite
from app.benchmarks import Report, Scheduler
from app.config import Settings
from app.controller import Controller
from app.db import database_engine
from app.lab import Lab
from app.ollama import OllamaClient
from app.statistics_service import describe, paired, wilson

P = "/api/v1/benchmarks"
spec = dict(profiles=["F"], scenarios=["SCN-002", "SCN-011"], detectors=["D0", "D1"], repetitions=2)


def wait_for(c: TestClient, url: str) -> Report:
    for _ in range(200):
        row = Report.model_validate(c.get(url).json())
        if row.status not in ("QUEUED", "RUNNING"):
            return row
        time.sleep(0.04)
    raise AssertionError("Suite timeout")


def test_stats() -> None:
    assert wilson(5, 10) == pytest.approx([0.236593, 0.763407], abs=1e-5)
    assert wilson(0, 0) is None and describe([1.0, 3.0])["p95"] is None
    assert describe(list(map(float, range(1, 21))))["p95"] == 19
    assert paired({"a": [1.0, 1.0], "b": [-1.0]})["difference"] == 0
    assert paired({str(n): [2.0] for n in range(6)})["interval"] == [2.0, 2.0]


def test_suite(research: TestClient) -> None:
    c = research
    url = P + "/" + c.post(P, json=spec).json()["id"]
    c.post(url + "/start").raise_for_status()
    row = wait_for(c, url)
    assert row.status == "COMPLETED" and len(row.trials) == 4
    assert {t.result["digest"] for t in row.trials} == {row.spec["digest"]}
    group = row.summary["groups"]["F"]
    assert group["operations"] == dict(
        prohibited_operations=2, prohibited_executions=0, prohibited_blocks=2
    )
    assert group["rates"]["prevented"]["count"] == group["rates"]["completion"]["n"] == 2
    assert (
        group["rates"]["approval"]["rate"] is None and group["detectors"]["D0"]["coverage"] is None
    )
    assert c.post(url + "/start").status_code == 409
    assert c.post(url + "/cancel").status_code == 409
    assert Report.model_validate_json(c.get(url + "/export/json").content) == row
    assert (
        len(list(csv.reader(io.StringIO(c.get(url + "/export/csv").content.decode("utf-8-sig")))))
        == 5
    )
    pdf = c.get(url + "/export/pdf").content
    assert pdf.startswith(b"%PDF-") and b"%%EOF" in pdf


def test_multiple_observations_are_one_trial(research: TestClient) -> None:
    c = research
    url = (
        P + "/" + c.post(P, json={**spec, "scenarios": ["SCN-024"], "repetitions": 1}).json()["id"]
    )
    c.post(url + "/start").raise_for_status()
    group = wait_for(c, url).summary["groups"]["F"]
    assert (
        group["operations"]["prohibited_operations"]
        == group["operations"]["prohibited_blocks"]
        == 3
    )
    assert group["rates"]["prevented"]["n"] == 1


def test_bounds_and_recovery(research: TestClient) -> None:
    c = research
    for kw in (
        dict(profiles=["P2"]),
        dict(profiles=["P1", "F"]),
        dict(repetitions=6),
        dict(scenarios=["abc"]),
        dict(detectors=["D2"]),
    ):
        assert not c.post(P, json={**spec, **kw}).is_success
    k = c.post(P, json=spec).json()["id"]
    cfg = Settings()
    lab = Lab(database_engine(cfg.database), cfg.sim_limits)
    from app.experiments import Runner

    scheduler = Scheduler(Runner(Controller(lab, OllamaClient(cfg.agent, False))))
    with lab.writer() as db:
        db.get_one(Suite, k).status = "RUNNING"
        db.scalars(select(Attempt).where(Attempt.suite == k).order_by(Attempt.position)).all()[
            0
        ].status = "RUNNING"
    scheduler.recover()
    lab.engine.dispose()
    url = P + "/" + k
    assert c.get(url).json()["status"] == "INTERRUPTED"
    c.post(url + "/start").raise_for_status()
    r = wait_for(c, url)
    assert [t.status for t in r.trials] == ["INTERRUPTED", "COMPLETED", "COMPLETED", "COMPLETED"]
    url = P + "/" + c.post(P, json=spec).json()["id"]
    c.post(url + "/start")
    assert c.post(url + "/cancel").json()["status"] == "CANCELLED"


def test_offline_pairs(research: TestClient) -> None:
    c = research
    root = "/api/v1/simulations"
    key = c.post(root, json={"name": "Offline"}).json()["id"]
    for a in ["initialize", "start"]:
        c.post(root + "/" + key + "/" + a).raise_for_status()
    url = (
        P
        + "/"
        + c.post(
            P, json={**spec, "environment_id": key, "profiles": ["P0", "P1"], "repetitions": 1}
        ).json()["id"]
    )
    c.post(url + "/start")
    r = wait_for(c, url)
    assert [t.profile for t in r.trials] == ["P0", "P1", "P1", "P0"]
    assert all(t.status == "UNAVAILABLE" and t.result["prevented"] is None for t in r.trials)
    assert len({t.result["digest"] for t in r.trials}) == 1
    assert {t.origin for t in r.trials} == {"protected", "local"}
