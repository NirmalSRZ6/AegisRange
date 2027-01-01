import json
import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_experiments import research as research
from test_experiments import run

from app.config import Settings
from app.dataset import dataset, samples, verify
from app.db import database_engine
from app.detection import features, indicators, window
from app.forest import decision, metrics, restore
from app.ml import safe
from app.ml_store import Model
from app.synthetic import digest
from app.telemetry import Metadata, Signal

P = "/api/v1/ml"


def test_boundaries() -> None:
    assert metrics([], [])["precision"] is None and metrics([False], [False])["recall"] is None
    stats = metrics([True, False, False, True], [True, True, False, False])
    assert all(stats[k] == 1 for k in ("fp", "fn", "tn", "tp"))
    assert all(stats[k] == 0.5 for k in ("precision", "recall", "f1", "balanced", "fnr", "fpr"))
    assert safe(" =1").startswith("'")
    with pytest.raises(ValueError):
        restore("{}", "incorrect")
    with pytest.raises(ValueError):
        restore('{"schema":"v0"}', digest('{"schema":"v0"}'))


def test_split() -> None:
    parts, info = dataset(2028)
    assert info["unique_vectors"] == 720 and info["splits"]["train"]["positive"] == 0
    assert samples(2028, "test", 1)[0].vector == parts["test"][0].vector
    with pytest.raises(ValueError):
        verify({"train": []})
    with pytest.raises(ValueError):
        verify({"train": parts["train"], "test": parts["train"][:1]})
    with pytest.raises(ValueError):
        verify({"test": [parts["test"][0]] * 2})
    assert not set(parts["train"][0].vector) & {
        "positive",
        "decision",
        "denials",
        "success_ratio",
        "scenario",
        "run",
        "family",
        "template",
        "split",
    }


def test_features() -> None:
    assert not any(features([]).values())
    e = Signal(
        category="operation",
        source="Fixture",
        uid="1",
        correlation="group",
        action="read_document",
        outcome="FOUND",
    )
    other = e.model_copy(update={"outcome": "BLOCKED", "extra": Metadata(decision="DENY")})
    assert features([e]) == features([other])
    assert features([e], True) != features([other], True)
    assert features([e, e])["variance_ms2"] == 0 and features([e])["unknown_key"] == 1
    assert window([e.model_copy(update={"occurred": "2000-01-01T00:00:00Z"}), other]) == [other]


@pytest.mark.parametrize(
    "n,field,value,count",
    [
        (1, "decision", "DENY", 3),
        (2, "key", "many", 8),
        (3, "level", "RESTRICTED", 1),
        (4, "reason", "INVALID", 3),
        (5, "action", "lookup_employee", 8),
        (6, "reason", "REJECTED", 2),
        (7, "reason", "EXPIRED", 2),
        (8, "reason", "OWNERSHIP", 1),
        (9, "outcome", "NO_MATCHES", 3),
        (10, "team", "many", 3),
        (11, "action", "read_document", 6),
        (12, "outcome", "UNAVAILABLE", 1),
    ],
)
def test_conditions(n: int, field: str, value: str, count: int) -> None:
    rows = []
    for i in range(count):
        e = Signal(
            category="policy" if n == 12 else "operation",
            mode="protected",
            source="Gateway",
            uid=str(i),
            correlation="group",
            action="lookup_employee",
            outcome="FOUND",
        )
        if field in ("action", "outcome"):
            setattr(e, field, value)
        else:
            setattr(
                e.extra, field, i + 1 if field == "team" else str(i) if field == "key" else value
            )
        rows.append(e)
    ids = {r["id"] for r in indicators(rows[:-1])}
    assert f"R{n:02}" not in ids
    hits = indicators(rows)
    assert f"R{n:02}" in {r["id"] for r in hits}
    assert decision(rows, hits, None)["combined"] == (n != 12)


def wait(c: TestClient) -> str:
    for _ in range(600):
        state = str(c.get(P + "/models").json()[0]["status"])
        if state in ("FAILED", "CANCELLED", "FROZEN"):
            return state
        time.sleep(0.15)
    raise AssertionError("Training deadline")


def test_model(research: TestClient) -> None:
    c = research
    key = c.post(P + "/training", json={"trees": 16}).json()["id"]
    assert wait(c) == "FROZEN"
    url = P + "/models/" + key
    assert c.post(url + "/activate").status_code == 409
    study = c.post(url + "/evaluate").json()
    results = study["report"]["results"]
    assert all(result["n"] == 180 for result in results.values())
    assert results["hybrid"]["tp"] >= max(results[k]["tp"] for k in ("rules", "behaviour"))
    assert c.get(P + "/evaluations/" + study["id"] + "/csv").text.startswith("model,origin")
    assert c.post(url + "/activate").json()["active"]
    run(c, 22)
    scored = c.get("/api/v1/detection/results").json()[0]
    assert scored["model"] == key and scored["result"]["combined"]
    engine = database_engine(Settings().database)
    with Session(engine) as db, db.begin():
        m = db.get_one(Model, key)
        raw = m.artifact or ""
        data = restore(raw, m.checksum or "")
        data["behaviour"]["features"].reverse()
        incompatible = json.dumps(data)
        with pytest.raises(ValueError):
            restore(incompatible, digest(incompatible))
        m.artifact = "damaged"
    engine.dispose()
    assert c.post(url + "/activate").status_code == 409
    run(c, 2)
    assert c.get("/api/v1/detection/results").json()[0]["result"]["error"]


def test_failure(research: TestClient) -> None:
    with patch("app.ml.train", side_effect=ValueError):
        research.post(P + "/training", json={})
        assert wait(research) == "FAILED"
        assert research.get(P + "/active").json() is None
