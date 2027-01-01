"""Transport fixtures only. No installed AgentShield service required."""

import asyncio
import json
from typing import Any

import httpx2 as http
import pytest
from pydantic import SecretStr, ValidationError

from app.shield import Shield, ShieldConfig

CFG = ShieldConfig(agent="a" * 32, code=SecretStr("b" * 43))


@pytest.mark.parametrize(
    ("mode", "decision"),
    [
        ("ALLOW", "ALLOW"),
        ("BLOCK", "DENY"),
        ("REQUIRE APPROVAL", "REQUIRE_APPROVAL"),
        ("other", "ERROR"),
        ("timeout", "UNAVAILABLE"),
        ("offline", "UNAVAILABLE"),
        ("invalid", "ERROR"),
        ("missing", "ERROR"),
        ("unsupported", "ERROR"),
        ("scope", "ERROR"),
        ("auth", "ERROR"),
        ("redirect", "ERROR"),
        ("oversize", "ERROR"),
        ("wrong_type", "ERROR"),
    ],
)
def test_contract(mode: str, decision: str) -> None:
    def handle(r: http.Request) -> http.Response:
        assert r.url.host == "127.0.0.1" and r.url.port == 8000
        if mode == "timeout":
            raise http.ReadTimeout("private")
        if mode == "offline":
            raise http.ConnectError("private")
        if r.url.path == "/api/health/ready":
            assert "authorization" not in r.headers
            return http.Response(200, json={"status": "ready", "sqlite": "ok"})
        assert r.url.path == "/api/lab/run" and r.headers["X-Workspace"] == "local"
        assert r.headers["X-Request-ID"] == "fixture" and r.headers["authorization"].startswith(
            "Bearer "
        )
        assert json.loads(r.content) == {"agent": "a" * 32, "scenario": "read", "preview": True}
        if mode == "redirect":
            return http.Response(302, headers={"Location": "https://other.invalid"})
        if mode == "auth":
            return http.Response(401)
        if mode == "invalid":
            return http.Response(200, content=b"{")
        if mode == "oversize":
            return http.Response(200, content=b"a" * 17000)
        doc: dict[str, Any] = dict(
            scenario="read",
            tool="read_document",
            resource="handbook",
            reason="private",
            model="simulation",
            version=1,
            decision=mode if mode in ("ALLOW", "BLOCK", "REQUIRE APPROVAL", "other") else "ALLOW",
        )
        if mode == "missing":
            doc.pop("reason")
        if mode == "scope":
            doc["resource"] = "inbox"
        if mode == "unsupported":
            doc["model"] = "other"
        if mode == "wrong_type":
            doc["version"] = True
        return http.Response(200, json=doc)

    result = asyncio.run(Shield(CFG, http.MockTransport(handle)).evaluate("read", "fixture"))
    assert result.decision == decision
    assert "private" not in result.model_dump_json()


def test_local_configuration() -> None:
    with pytest.raises(ValidationError):
        ShieldConfig.model_validate({**CFG.model_dump(), "url": "http://other.invalid"})
    assert asyncio.run(Shield().check()).state == "unconfigured"
