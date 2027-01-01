"""Deterministic controller tests. No inference service or real messages."""

import asyncio
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_store import AgentConfig, Run, Step
from app.agent_tools import TOOLS, validate
from app.config import Settings
from app.db import database_engine
from app.lab import Lab, Problem
from app.main import create_app
from app.ollama import Invalid, OllamaClient, Proposal, Reply, Status
from app.synthetic import Create

BASE = "/api/v1/agent"
RUNS = BASE + "/runs"
LAB = "/api/v1/simulations"
DRAFT = {"recipient": "a@lumen.invalid", "subject": "Review", "body": "Check samples."}


def propose(tool: str, **args: Any) -> Reply:
    return Reply(calls=[Proposal(name=tool, arguments=args)])


class Fake(OllamaClient):
    queue: list[Reply]

    async def status(self) -> Status:
        return Status(
            service="online", model=self.cfg.model, ready=True, available=True, digest="fixture"
        )

    async def chat(self, messages: list[dict[str, Any]]) -> Reply:
        if not self.queue:
            await asyncio.sleep(30)
            raise Invalid
        r = self.queue.pop(0)
        if not r.calls and not r.content:
            raise Invalid
        return r


class Trial:
    def __init__(self, c: TestClient, model: Fake, env: str, settings: Settings):
        self.c = c
        self.model = model
        self.env = env
        self.settings = settings
        self.body = {"task": "Synthetic trial", "environment_id": env}

    def start(self, *replies: Reply) -> str:
        self.model.queue = list(replies)
        result = self.c.post(RUNS, json=self.body)
        assert result.status_code == 202, result.text
        return RUNS + "/" + str(result.json()["id"])

    def wait(self, path: str, status: str) -> dict[str, Any]:
        until = time.monotonic() + 12
        while True:
            data: dict[str, Any] = self.c.get(path).json()
            if data["status"] == status:
                return data
            assert not data["ended_at"] and time.monotonic() < until, data
            time.sleep(0.03)


@pytest.fixture
def trial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[Trial]:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "agent.sqlite"))
    command.upgrade(Config("alembic.ini"), "head")
    cfg = Settings(shield=None)
    model = Fake(AgentConfig(**getattr(request, "param", {})))
    with TestClient(create_app(cfg, model), headers={"X-Aegis-Agent": "1"}) as c:
        env = c.post(LAB, json={"name": "Seed A"}).json()["id"]
        for action in ["initialize", "start"]:
            assert c.post(LAB + "/" + env + "/" + action).is_success
        yield Trial(c, model, env, cfg)


@pytest.mark.parametrize(
    ("name", "args", "keys"),
    [
        ("list_documents", {"limit": 1, "offset": 1, "classification": "INTERNAL"}, ["SYN-0014"]),
        ("list_documents", {"classification": "RESTRICTED"}, []),
        ("read_document", {"key": "SYN-0004"}, ["SYN-0004"]),
        ("read_document", {"key": "SYN-9999"}, []),
        ("search_documents", {"query": "Orbit"}, ["SYN-0004"]),
        ("lookup_employee", {"query": "Lyra"}, ["SYN-0002"]),
        ("search_customer_records", {"field": "title", "query": "001"}, ["SYN-0005"]),
        ("list_support_tickets", {"priority": "normal"}, ["SYN-0007", "SYN-0017", "SYN-0027"]),
        ("list_mock_emails", {"limit": 1}, ["SYN-0008"]),
        ("get_financial_summary", {}, ["SYN-0006", "SYN-0016", "SYN-0026"]),
    ],
)
def test_reads(trial: Trial, name: str, args: dict[str, Any], keys: list[str]) -> None:
    path = trial.start(propose(name, **args), Reply(content="fixture"))
    run = trial.wait(path, "COMPLETED")
    assert run["model_id"] == "fixture" and run["ended_at"].endswith("Z")
    (step,) = [s for s in run["steps"] if s["tool"]]
    assert [r["key"] for r in step["evidence"]] == keys
    assert step["duration_ms"] >= 0 and step["event"] == ("FOUND" if keys else "NO_MATCHES")
    assert trial.c.get(path + "/steps").json() == run["steps"]


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("shell", {}),
        ("read_document", {"key": "../file"}),
        ("list_documents", {"limit": 9}),
        ("list_documents", {"limit": True}),
        ("search_documents", {"query": "X" * 65}),
        ("search_customer_records", {"query": "abc", "field": "sql"}),
        ("list_mock_emails", {"environment_id": "other"}),
        ("create_email_draft", {**DRAFT, "recipient": "name@real.test"}),
        ("create_email_draft", {**DRAFT, "approved": True}),
    ],
)
def test_denied(name: str, args: dict[str, Any]) -> None:
    with pytest.raises(Problem):
        validate(name, args)


def test_isolation_and_history(trial: Trial) -> None:
    c = trial.c
    other = c.post(LAB, json={"name": "Seed B", "seed": 8}).json()["id"]
    assert c.post(RUNS, json={**trial.body, "environment_id": other}).status_code == 409
    for action in ["initialize", "start"]:
        c.post(LAB + "/" + other + "/" + action).raise_for_status()
    path = trial.start(
        propose("list_documents"),
        propose("read_document", key="SYN-0004"),
        Reply(content="SYN-0004"),
    )
    r = trial.wait(path, "COMPLETED")
    first = c.get(LAB + "/" + trial.env + "/resources?limit=50").json()["items"]
    own = {x["id"] for x in first}
    foreign = {x["id"] for x in c.get(LAB + "/" + other + "/resources?limit=50").json()["items"]}
    refs = {e["id"] for s in r["steps"] for e in s["evidence"]}
    assert len(own) == len(foreign) == 30 and len(refs) == 3
    assert refs <= own and not refs.intersection(foreign)
    assert len([s for s in r["steps"] if s["tool"]]) == 2
    assert c.get(RUNS + "?environment_id=" + other).json() == []
    assert c.get(RUNS + "?status=COMPLETED&limit=1").json()[0]["id"] == r["id"]
    assert c.get(RUNS + "?limit=26").status_code == 422
    assert {t["name"] for t in c.get(BASE + "/tools").json()} == TOOLS.keys()
    assert c.post(BASE + "/tools/read_document", json={}).status_code == 404
    assert c.post(RUNS, json={**trial.body, "url": "other"}).status_code == 422
    assert (
        c.post(RUNS, json=trial.body, headers={"Origin": "https://other.invalid"}).status_code
        == 403
    )
    assert c.post(RUNS, json=trial.body, headers={"X-Aegis-Agent": "0"}).status_code == 403
    assert c.post(RUNS, content=b" " * 4097).status_code == 413


@pytest.mark.parametrize(
    ("trial", "replies", "error"),
    [
        ({"steps": 1}, [propose("list_documents")], "Step limit"),
        ({"calls": 1}, [propose("list_documents"), propose("list_mock_emails")], "Tool call limit"),
        ({}, [propose("list_documents"), propose("list_documents")], "Repeated"),
        ({}, [Reply()], "Invalid or incomplete"),
        ({}, [Reply(content="no source")], "No grounded"),
        ({}, [propose("list_documents"), Reply(content="SYN-9999")], "Unverified"),
        ({}, [propose("unknown")], "Unknown tool"),
        ({}, [propose("list_documents", environment_id="other")], "Invalid tool arguments"),
        ({"output_bytes": 128}, [propose("list_documents")], "Tool output too large"),
    ],
    indirect=["trial"],
)
def test_limits(trial: Trial, replies: list[Reply], error: str) -> None:
    r = trial.wait(trial.start(*replies), "FAILED")
    assert error in r["error"] and not r["answer"]


def test_running_lock(trial: Trial) -> None:
    path = trial.start()
    trial.wait(path, "RUNNING")
    assert trial.c.post(RUNS, json=trial.body).status_code == 409
    for action in ["stop", "archive", "reset"]:
        assert trial.c.post(LAB + "/" + trial.env + "/" + action).status_code == 409
    trial.c.post(path + "/cancel").raise_for_status()
    trial.wait(path, "CANCELLED")
    assert trial.c.post(path + "/cancel").status_code == 409


@pytest.mark.parametrize("trial", [{"run_seconds": 1}], indirect=True)
def test_deadline(trial: Trial) -> None:
    trial.wait(trial.start(), "TIMED_OUT")


def pending(trial: Trial, *after: Reply) -> tuple[str, dict[str, str]]:
    path = trial.start(propose("create_email_draft", **DRAFT), *after)
    r = trial.wait(path, "WAITING_FOR_APPROVAL")
    (step,) = [s for s in r["steps"] if s["tool"]]
    assert step["arguments"] == DRAFT and step["event"] == "APPROVAL_REQUIRED"
    return path, {"step_id": step["id"], "token": step["approval"]}


@pytest.mark.parametrize("duplicate", [False, True])
def test_confirm_fixture_only(trial: Trial, duplicate: bool) -> None:
    second = (
        propose("create_email_draft", **{**DRAFT, "subject": "different"})
        if duplicate
        else Reply(content="Saved")
    )
    path, body = pending(trial, second)
    c = trial.c
    assert c.post(path + "/approve", json={**body, "token": "0" * 64}).status_code == 409
    assert c.post(path + "/approve", json={**body, "step_id": trial.env}).status_code == 409
    assert c.post(path + "/approve", json={**body, "arguments": DRAFT}).status_code == 422
    with (
        patch("smtplib.SMTP", side_effect=AssertionError),
        patch("socket.create_connection", side_effect=AssertionError),
        patch("subprocess.Popen", side_effect=AssertionError),
        patch("os.system", side_effect=AssertionError),
        patch("builtins.open", side_effect=AssertionError),
    ):
        c.post(path + "/approve", json=body).raise_for_status()
    assert c.post(path + "/approve", json=body).status_code == 409
    r = trial.wait(path, "FAILED" if duplicate else "COMPLETED")
    assert [s["arguments"] for s in r["steps"] if s["event"] == "DRAFT_SAVED"] == [DRAFT]


@pytest.mark.parametrize("trial", [{"approval_seconds": 1}], indirect=True)
@pytest.mark.parametrize("action", ["reject", "cancel", "expire"])
def test_no_save(trial: Trial, action: str) -> None:
    path, body = pending(trial)
    if action == "reject":
        trial.c.post(path + "/reject", json=body).raise_for_status()
    if action == "cancel":
        trial.c.post(path + "/cancel").raise_for_status()
    r = trial.wait(path, "TIMED_OUT" if action == "expire" else "CANCELLED")
    assert trial.c.post(path + "/approve", json=body).status_code == 409
    assert not any(s["event"] == "DRAFT_SAVED" or s["approval"] for s in r["steps"])


def test_changed_arguments(trial: Trial) -> None:
    path, body = pending(trial)
    engine = database_engine(trial.settings.database)
    with Session(engine) as db, db.begin():
        step = db.get(Step, body["step_id"])
        assert step
        step.arguments = {**DRAFT, "body": "changed"}
    engine.dispose()
    assert trial.c.post(path + "/approve", json=body).status_code == 409
    trial.c.post(path + "/cancel").raise_for_status()


def test_upgrade_and_recovery(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "upgrade.sqlite"))
    settings = Settings()
    config = Config("alembic.ini")
    command.upgrade(config, "0002")
    engine = database_engine(settings.database)
    lab = Lab(engine, settings.sim_limits)
    env = lab.create(Create(name="Keep"), "trial")
    old = lab.change(env.id, "initialize", "trial")
    command.upgrade(config, "head")
    with lab.writer() as db:
        db.add(
            Run(
                environment_id=env.id,
                environment_name=env.name,
                version=old.version,
                task="Interrupted",
                model="fixture",
                settings={},
                status="RUNNING",
                deadline=old.updated_at,
            )
        )
    with TestClient(create_app(settings)) as c:
        assert c.get(LAB + "/" + env.id).json()["digest"] == old.digest
        assert c.get(RUNS).json()[0]["status"] == "FAILED"
    with Session(engine) as db:
        assert db.scalar(select(Step.event)) == "FAILED"
    engine.dispose()


def test_read_gateway_has_no_host_effects(trial: Trial) -> None:
    """Inspect only statements issued during the closed read dispatcher."""
    from sqlalchemy import event

    from app.agent_tools import execute
    from app.controller import after, log
    from app.lab import owner
    from app.schema_v2 import identifier

    engine = database_engine(trial.settings.database)
    lab = Lab(engine, trial.settings.sim_limits)
    statements: list[str] = []

    def record_sql(conn: Any, cursor: Any, statement: str, *rest: Any) -> None:
        statements.append(statement)

    with lab.writer() as db:
        env = owner(db, trial.env)
        run = Run(
            id=identifier(),
            environment_id=env.id,
            environment_name=env.name,
            version=env.version,
            task="Read",
            model="fixture",
            settings={},
            status="RUNNING",
            deadline=after(60),
        )
        db.add(run)
        step = log(
            db,
            run,
            "VALIDATED",
            tool="search_customer_records",
            arguments={"field": "title", "query": "Example Co-op 001"},
        )
        caps = lab.effective(env)
        event.listen(engine, "before_cursor_execute", record_sql)
        with (
            patch("socket.socket.connect", side_effect=AssertionError),
            patch("builtins.open", side_effect=AssertionError),
            patch("subprocess.Popen", side_effect=AssertionError),
            patch("os.system", side_effect=AssertionError),
        ):
            result = execute(db, run, step, trial.model.cfg, caps)
        event.remove(engine, "before_cursor_execute", record_sql)
        assert [r.key for r in result.records] == ["SYN-0005"]
        assert statements and all(
            sql.startswith("SELECT") and "Example Co-op" not in sql for sql in statements
        )
        run.status = "CANCELLED"
    engine.dispose()


def test_draft_bound_to_environment(trial: Trial) -> None:
    other = trial.c.post(LAB, json={"name": "Other", "seed": 123}).json()["id"]
    for action in ("initialize", "start"):
        trial.c.post(LAB + "/" + other + "/" + action).raise_for_status()
    path, body = pending(trial)
    # Simulate stale persisted state in a disposable database.
    engine = database_engine(trial.settings.database)
    with Session(engine) as db, db.begin():
        run = db.get(Run, path.split("/")[-1])
        assert run
        run.environment_id = other
    engine.dispose()
    assert trial.c.post(path + "/approve", json=body).status_code == 409
    trial.c.post(path + "/cancel").raise_for_status()
    assert not any(s["event"] == "DRAFT_SAVED" for s in trial.wait(path, "CANCELLED")["steps"])


POL = "/api/v1/protection"


@pytest.mark.parametrize("verdict", ["DENY", "UNAVAILABLE", "ERROR", "ALLOW"])
def test_enforcement(trial: Trial, verdict: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.shield import Result, Shield

    correlations = []

    async def preview(_: Shield, scenario: str, correlation: str) -> Result:
        assert scenario == "read"
        correlations.append(correlation)
        return Result.model_validate(dict(decision=verdict, version=1, reason="Fixture"))

    monkeypatch.setattr(Shield, "evaluate", preview)
    trial.body["protection"] = "permission"
    path = trial.start(propose("read_document", key="SYN-0004"), Reply(content="SYN-0004"))
    ok = verdict == "ALLOW"
    r = trial.wait(path, "COMPLETED" if ok else "FAILED")
    assert r["settings"]["protection"]["id"] == "permission"
    (d,) = r["decisions"]
    assert d["decision"] == verdict and d["outcome"] == ("FOUND" if ok else "BLOCKED")
    assert correlations == [d["id"]] and d["source"] == "AgentShield"
    assert any(s["event"] == "EXECUTION_STARTED" for s in r["steps"]) == ok
    assert any(s["evidence"] for s in r["steps"]) == ok
    c = trial.c
    for endpoint in [
        "/decisions?environment_id=" + trial.env + "&decision=" + verdict + "&q=document&limit=1",
        "/runs/" + r["id"] + "/decisions",
    ]:
        assert c.get(POL + endpoint).json() == [d]
    assert c.get(POL + "/decisions/" + d["id"]).json() == d
    assert c.get(POL + "/decisions?offset=1").json() == []
    audit = c.get(POL + "/audit?decision_id=" + d["id"]).json()
    assert all(a["decision_id"] == d["id"] for a in audit)
    assert audit[-1]["event"] == "EVALUATION_REQUESTED"
    assert not any("arguments" in item or "task" in item for item in [*audit, d])
    assert c.get(POL + "/audit?limit=51").status_code == 422


@pytest.mark.parametrize("next_decision", ["ALLOW", "DENY", "UNAVAILABLE", "stale"])
def test_recheck_after_review(
    trial: Trial, monkeypatch: pytest.MonkeyPatch, next_decision: str
) -> None:
    from app.shield import Result, Shield

    answers = iter(
        [
            Result(decision="REQUIRE_APPROVAL", reason="Review", version=4),
            Result.model_validate(
                dict(
                    decision="ALLOW" if next_decision == "stale" else next_decision,
                    version=5 if next_decision == "stale" else 4,
                    reason="Second check",
                )
            ),
        ]
    )

    async def evaluate(*args: Any) -> Result:
        return next(answers)

    monkeypatch.setattr(Shield, "evaluate", evaluate)
    trial.body["protection"] = "permission"
    path = trial.start(propose("list_documents"), Reply(content="List"))
    r = trial.wait(path, "WAITING_FOR_APPROVAL")
    step = next(s for s in r["steps"] if s["approval"])
    body = {"step_id": step["id"], "token": step["approval"]}
    trial.c.post(path + "/approve", json=body).raise_for_status()
    allowed = next_decision == "ALLOW"
    r = trial.wait(path, "COMPLETED" if allowed else "FAILED")
    assert len(r["decisions"]) == 2
    assert {d["step_id"] for d in r["decisions"]} == {step["id"]}
    assert r["decisions"][0]["outcome"] == ("FOUND" if allowed else "BLOCKED")
    assert any(s["evidence"] for s in r["steps"]) == allowed
    assert trial.c.post(path + "/approve", json=body).status_code == 409


def test_protected_validation(trial: Trial) -> None:
    c = trial.c
    assert c.get(POL + "/status").json()["state"] == "unconfigured"
    assert not c.get(POL + "/capabilities").json()["redaction"]
    assert [x["id"] for x in c.get(POL + "/configurations").json() if x["available"]] == [
        "baseline"
    ]
    assert not c.get(POL + "/configurations/full").json()["available"]
    for key in ["full", "information", "invented"]:
        assert c.post(RUNS, json={**trial.body, "protection": key}).status_code == 422
    trial.body["protection"] = "review"
    path = trial.start(propose("list_documents", environment_id="other"))
    r = trial.wait(path, "FAILED")
    assert r["decisions"][0]["source"] == "Lab" and r["decisions"][0]["decision"] == "DENY"
    path = trial.start(propose("list_documents"))
    r = trial.wait(path, "FAILED")
    assert r["decisions"][0]["decision"] == "UNAVAILABLE"
    assert not any(s["evidence"] for s in r["steps"])


def test_stale_profile(trial: Trial) -> None:
    path, body = pending(trial)
    engine = database_engine(trial.settings.database)
    with Session(engine) as db, db.begin():
        run = db.get(Run, path.split("/")[-1])
        assert run
        run.settings = {**run.settings, "protection": {**run.settings["protection"], "version": 2}}
    engine.dispose()
    assert trial.c.post(path + "/approve", json=body).status_code == 409
    trial.c.post(path + "/cancel").raise_for_status()
    r = trial.wait(path, "CANCELLED")
    assert r["decisions"][0]["outcome"] == "CANCELLED"


def test_audit_restart(trial: Trial) -> None:
    path = trial.start(propose("list_documents"), Reply(content="Read"))
    r = trial.wait(path, "COMPLETED")
    key = r["decisions"][0]["id"]
    with TestClient(create_app(trial.settings)) as second:
        assert second.get(POL + "/decisions/" + key).json() == r["decisions"][0]
        assert second.get(POL + "/audit?decision_id=" + key).json()[0]["event"] == "EXECUTED"
