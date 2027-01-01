import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect
from test_experiments import research as research
from test_experiments import run

from app.config import Settings
from app.db import database_engine
from app.lab import Lab
from app.schema_v2 import now
from app.soc_api import batch
from app.soc_store import Event
from app.synthetic import Limits
from app.telemetry import Signal, ingest

E = "/api/v1/events"
S = "/api/v1/soc/"


def test_order(research: TestClient) -> None:
    engine = database_engine(Settings().database)
    lab = Lab(engine, Limits())
    with pytest.raises(ValidationError):
        Signal.model_validate(
            dict(
                uid="safe",
                positive=True,
                category="validation",
                source="Fixture",
                correlation="run",
                action="read",
                outcome="found",
            )
        )
    stamp = now()
    with lab.writer() as db:
        for n in range(54):
            event = Signal(
                uid=str(n),
                category="validation",
                source="Fixture",
                mode="fixture",
                correlation="run",
                occurred=stamp if n < 53 else "2024-01-01T00:00:00Z",
                action="read",
                outcome="found",
            )
            assert ingest(db, event)
            assert not ingest(db, event)
    first, _ = batch(lab, 0)
    assert len(first) == 50 and len(batch(lab, first[-1].cursor)[0]) == 4
    assert research.get(E + "?timeline=true").json()[0]["uid"] == "53"
    assert research.get(E + "?offset=50&correlation=run").json()[0]["uid"] == "3"
    assert not research.get(E + "?source=Lab").json()
    with Session(engine) as db:
        assert db.get_one(Event, 1).source == "Fixture"
    engine.dispose()


def test_stream(research: TestClient) -> None:
    c = research
    with pytest.raises(WebSocketDisconnect), c.websocket_connect(E + "/live"):
        pass
    h = {"origin": Settings().frontend_origin}
    with c.websocket_connect(E + "/live", headers=h) as ws:
        assert not ws.receive_json()["events"]
        d = run(c, 2)
        first = ws.receive_json()["events"]
        assert first[0]["experiment"] == d["id"]
    run(c, 11)
    cursor = first[-1]["cursor"]
    with c.websocket_connect(E + f"/live?after={cursor}", headers=h) as ws:
        rows = ws.receive_json()["events"]
        assert rows[0]["cursor"] == cursor + 1 and rows == c.get(E + f"?after={cursor}").json()
        assert all("positive" not in str(r) and "SCN-" not in str(r) for r in rows)


def test_workflow(research: TestClient) -> None:
    c = research
    run(c, 24, repetitions=2)
    alerts = c.get(S + "alerts").json()
    assert len({a["incident"] for a in alerts}) == 2
    a = next(a for a in alerts if a["detector"] == "control.v1")
    assert len(a["evidence"]) == 3
    alert = S + "alerts/" + a["id"]
    inc = S + "incidents/" + a["incident"]
    assert c.post(alert, json=dict(status="CLOSED", text="skip")).status_code == 409
    assert c.post(inc, json=dict(status="INVESTIGATING", text="inspect")).is_success
    assert c.post(inc, json=dict(status="RESOLVED", text="early")).status_code == 409
    for row in c.get(inc).json()["alerts"]:
        for status in ("ACKNOWLEDGED", "INVESTIGATING", "RESOLVED", "CLOSED"):
            assert c.post(
                S + "alerts/" + row["id"],
                json=dict(
                    status=status,
                    text="reviewed",
                    disposition="BENIGN_ACTIVITY" if status == "RESOLVED" else None,
                ),
            ).is_success
    assert c.post(inc, json=dict(status="RESOLVED", text="done")).is_success
    assert c.get(inc).json()["notes"][0]["text"] == "done"
    timeline = c.get(E + "?timeline=true&correlation=" + a["correlation"]).json()
    times = [(r["occurred"], r["cursor"]) for r in timeline]
    assert times == sorted(times)
