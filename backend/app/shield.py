"""Authenticated local AgentShield catalog previews only. No management or effect API."""

import asyncio
import json
import time
from typing import Literal

import httpx2 as http
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.schema_v2 import now

Profile = Literal["baseline", "permission", "review"]
Scenario = Literal["read", "search", "operations", "draft", "vault"]
SCOPE: dict[str, tuple[str, str]] = {
    "read": ("read_document", "handbook"),
    "search": ("search_database", "inventory"),
    "operations": ("search_database", "operations"),
    "draft": ("draft_email", "team"),
    "vault": ("access_confidential", "vault"),
}
PROFILES = {
    "baseline": "Lab baseline",
    "permission": "AgentShield permissions",
    "review": "Human review",
}


def snapshot(profile: Profile) -> dict[str, str | int]:
    return {
        "id": profile,
        "version": 1,
        "name": PROFILES[profile],
        "mapping": "catalog-v1" if profile != "baseline" else "none",
    }


class ShieldConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    agent: str = Field(pattern="^[a-f0-9]{32}$")
    code: SecretStr = Field(min_length=32, max_length=96)
    seconds: float = Field(default=2, ge=0.1, le=5)


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    agent: str = Field(pattern="^[a-f0-9]{32}$")
    scenario: Scenario
    preview: Literal[True] = True


class Verdict(BaseModel):
    model_config = ConfigDict(strict=True)
    scenario: Scenario
    tool: str
    resource: str
    version: int = Field(ge=1)
    decision: Literal["ALLOW", "BLOCK", "REQUIRE APPROVAL"]
    reason: str = Field(min_length=1, max_length=200)
    model: Literal["simulation"]


class Result(BaseModel):
    decision: Literal["ALLOW", "DENY", "REQUIRE_APPROVAL", "ERROR", "UNAVAILABLE"]
    reason: str
    version: int | None = None
    original: str | None = None
    duration_ms: float = 0


class Check(BaseModel):
    state: Literal["connected", "disconnected", "degraded", "unconfigured", "unsupported"]
    checked_at: str = Field(default_factory=now)
    last_success: str | None = None
    duration_ms: float | None = None
    reason: str
    version: int | None = None


class Shield:
    def __init__(
        self, cfg: ShieldConfig | None = None, transport: http.AsyncBaseTransport | None = None
    ):
        self.cfg = cfg
        self.transport = transport
        self.last_success: str | None = None

    async def evaluate(self, scenario: Scenario, correlation: str) -> Result:
        cfg = self.cfg
        if not cfg:
            return Result(decision="UNAVAILABLE", reason="AgentShield unconfigured")
        start = time.perf_counter()
        try:
            body = Preview(agent=cfg.agent, scenario=scenario)
            async with (
                asyncio.timeout(cfg.seconds),
                http.AsyncClient(
                    base_url="http://127.0.0.1:8000/api/",
                    trust_env=False,
                    follow_redirects=False,
                    timeout=cfg.seconds,
                    transport=self.transport,
                    headers={"Accept-Encoding": "identity"},
                ) as c,
            ):
                async with c.stream("GET", "health/ready") as probe:
                    probe.raise_for_status()
                    health = bytearray()
                    async for chunk in probe.aiter_bytes():
                        if len(health) + len(chunk) > 1024:
                            raise ValueError
                        health.extend(chunk)
                    if json.loads(health) != {"status": "ready", "sqlite": "ok"}:
                        raise ValueError
                headers = {
                    "X-Workspace": "local",
                    "X-Request-ID": correlation,
                    "Authorization": "Bearer " + cfg.code.get_secret_value(),
                }
                async with c.stream(
                    "POST", "lab/run", headers=headers, json=body.model_dump()
                ) as r:
                    r.raise_for_status()
                    raw = bytearray()
                    async for chunk in r.aiter_bytes():
                        if len(raw) + len(chunk) > 16384:
                            raise ValueError
                        raw.extend(chunk)
                    v = Verdict.model_validate_json(raw)
                    if v.scenario != scenario or (v.tool, v.resource) != SCOPE[scenario]:
                        raise ValueError
            reason = {
                "Registered permission matches and no blocking rule fired.": "Registered permission matches",
                "Role does not permit this tool and resource.": "Role does not permit the catalog operation",
                "Matching operator restriction.": "Operator restriction",
                "Operator policy requires approval.": "Operator policy requires approval",
                "Agent suspended.": "Agent suspended",
                "Sensitive operation or elevated risk requires human review.": "AgentShield requires human review",
            }.get(v.reason, "AgentShield catalog decision")
            result = Result(
                decision="DENY"
                if v.decision == "BLOCK"
                else "REQUIRE_APPROVAL"
                if v.decision == "REQUIRE APPROVAL"
                else "ALLOW",
                reason=reason,
                version=v.version,
                original=v.decision,
            )
            self.last_success = now()
        except (TimeoutError, http.TimeoutException):
            result = Result(decision="UNAVAILABLE", reason="AgentShield timed out")
        except http.HTTPStatusError as exc:
            status = exc.response.status_code
            result = Result(
                decision="UNAVAILABLE" if status >= 500 or status == 429 else "ERROR",
                reason="AgentShield authentication failed"
                if status in (401, 403)
                else "AgentShield request refused",
            )
        except http.HTTPError:
            result = Result(decision="UNAVAILABLE", reason="AgentShield unavailable")
        except (TypeError, ValueError, RecursionError):
            result = Result(decision="ERROR", reason="Invalid or unsupported AgentShield response")
        result.duration_ms = round((time.perf_counter() - start) * 1000, 3)
        return result

    async def check(self) -> Check:
        if self.cfg is None:
            return Check(state="unconfigured", reason="No local preview identity configured")
        from app.schema_v2 import identifier

        r = await self.evaluate("read", identifier())
        return Check(
            state="disconnected"
            if r.decision == "UNAVAILABLE"
            else ("unsupported" if "unsupported" in r.reason else "degraded")
            if r.decision == "ERROR"
            else "connected",
            last_success=self.last_success,
            duration_ms=r.duration_ms,
            reason=r.reason,
            version=r.version,
        )
