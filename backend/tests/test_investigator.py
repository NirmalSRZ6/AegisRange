import asyncio
import json
import time
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from test_evidence import create
from test_experiments import research as research

from app.investigator import Answer, Fact, review_answer, validate
from app.ollama import Reply, Status

P = "/api/v1/investigator"
ONLINE = Status(service="online", model="local", available=True, digest="test")


def request(url: str) -> dict[str, str]:
    return dict(collection=url.split("/")[-1], question="Which operation is recorded?")


def complete(c: TestClient, url: str) -> dict[str, Any]:
    r = c.post(P, json=request(url))
    r.raise_for_status()
    for _ in range(100):
        m: dict[str, Any] = c.get(P + "/" + r.json()["id"]).json()
        if m["status"] != "RUNNING":
            return m
        time.sleep(0.015)
    raise AssertionError("Timed out")


def reply(facts: list[dict[str, str]]) -> Reply:
    return Reply(
        content=json.dumps(dict(facts=facts, interpretation="none", recommendation="none"))
    )


def test_gate_and_offline(research: TestClient) -> None:
    c = research
    url = create(c)
    assert not c.post(P, json=request(url)).is_success
    assert c.post(P, json={**request(url), "question": "<script>"}).status_code == 422
    c.post(url + "/verify").raise_for_status()
    m = complete(c, url)
    assert m["status"] == "UNAVAILABLE"
    assert not c.get(P + "/" + m["id"] + "/export/pdf").is_success


def test_scope_read_only(research: TestClient) -> None:
    c = research
    url = create(c)
    other = create(c)
    c.post(url + "/verify").raise_for_status()
    before = c.post(url + "/view").json()["items"]
    ids = {r["id"] for r in before}
    foreign = {r["id"] for r in c.post(other + "/view").json()["items"]}

    async def select(messages: list[dict[str, Any]], schema: dict[str, Any]) -> Reply:
        rows = json.loads(messages[1]["content"])["rows"]
        assert 0 < len(rows) <= 12 and sum(len(json.dumps(r)) for r in rows.values()) <= 4400
        assert {r["evidence"] for r in rows.values()} <= ids
        assert not any(i in str(messages) for i in foreign)
        assert "truth" not in str(messages) and "command" not in schema["properties"]
        key = next(k for k, v in rows.items() if v["kind"] == "operation")
        return reply([dict(ref=key, field="action", value="read_document")])

    with (
        patch("app.ollama.OllamaClient.status", return_value=ONLINE),
        patch("app.ollama.OllamaClient.investigate", side_effect=select),
        patch("app.controller.execute") as execute,
        patch("app.shield.Shield.evaluate") as policy,
    ):
        m = complete(c, url)
        assert m["status"] == "COMPLETED" and m["answer"]["claims"][0]["id"] in ids
        assert c.post(url + "/view").json()["items"] == before
        assert not c.get(P + "?collection=" + request(other)["collection"]).json()
        assert c.get(P + "/" + m["id"] + "/export/pdf").content.startswith(b"%PDF")
        assert c.get(P + "/" + m["id"] + "/export/json").json()["answer"] == m["answer"]
        execute.assert_not_called()
        policy.assert_not_called()


def test_rejection_recovery_and_missing(research: TestClient) -> None:
    c = research
    url = create(c)
    c.post(url + "/verify").raise_for_status()
    invalid = [
        reply([dict(ref="E99", field="record", value="invented")]),
        reply([dict(ref="E1", field="kind", value="other")]),
    ]
    with (
        patch("app.ollama.OllamaClient.status", return_value=ONLINE),
        patch(
            "app.ollama.OllamaClient.investigate",
            side_effect=[*invalid, Reply(content="malformed"), reply([])],
        ),
    ):
        m = complete(c, url)
        assert m["status"] == "REJECTED" and m["answer"]["rejected"] == ["Unverified claim"] * 2
        m = complete(c, url)
        assert (
            m["answer"]["insufficient"]
            and m["answer"]["retries"] == 1
            and not m["answer"]["claims"]
        )


def test_advice_requires_support() -> None:
    a = Answer(
        facts=[Fact(ref="E1", field="decision", value="DENY")],
        interpretation="policy enforced",
        recommendation="review permissions",
    )
    rows = {
        "E1": dict(
            evidence="id", record="ref", decision="DENY", source="Gateway", utc="t", kind="decision"
        )
    }
    assert validate(a, rows)["recommendation"] == "review permissions"
    with pytest.raises(ValueError):
        validate(a.model_copy(update={"recommendation": "review detector"}), rows)
    with pytest.raises(ValueError):
        validate(a, {"E1": {**rows["E1"], "decision": "ALLOW"}})


def test_cancel(research: TestClient) -> None:
    c = research
    url = create(c)
    c.post(url + "/verify").raise_for_status()

    async def slow(*args: Any) -> Reply:
        await asyncio.sleep(10)
        return reply([])

    with (
        patch("app.ollama.OllamaClient.status", return_value=ONLINE),
        patch("app.ollama.OllamaClient.investigate", side_effect=slow),
    ):
        key = c.post(P, json=request(url)).json()["id"]
        assert not c.post(P, json=request(url)).is_success
        assert c.post(P + "/" + key + "/cancel").json()["status"] == "CANCELLED"
        assert c.get(P + "/" + key).json()["status"] == "CANCELLED"


@pytest.mark.parametrize(
    "field,value,category,allowed",
    [
        ("decision", "DENY", "review permissions", True),
        ("decision", "ALLOW", "review permissions", False),
        ("reason", "REJECTED", "review approval", True),
        ("reason", "EXPIRED", "review approval", True),
        ("reason", "STALE", "review approval", True),
        ("reason", "FIXTURE_APPROVED", "review approval", False),
    ],
)
def test_review_support(field: str, value: str, category: str, allowed: bool) -> None:
    context = {
        "E1": {
            "evidence": "one",
            "record": "one",
            "source": "synthetic",
            "utc": "now",
            "kind": "operation",
            field: value,
        }
    }
    question = "Recommend a defensive review for the " + field + "."
    a = review_answer(json.dumps({"recommendation": category}), question, context)
    if allowed:
        result = validate(a, context, question)
        assert result["origin"] == "application" and result["claims"][0]["value"] == value
        assert validate(a.model_copy(update={"recommendation": "none"}), context, question)["guide"]
    else:
        with pytest.raises(ValueError, match="Unsupported advice"):
            validate(a, context, question)


def test_missing_detector_cannot_support_review() -> None:
    question = "Recommend a review for detector R07."
    a = review_answer('{"recommendation":"review detector"}', question, {})
    with pytest.raises(ValueError, match="Unsupported advice"):
        validate(a, {}, question)
    with pytest.raises(ValueError):
        review_answer('{"recommendation":"none","action":"write"}', question, {})
