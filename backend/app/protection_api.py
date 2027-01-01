"""Read-only protection views. No arbitrary policy forwarding or mutation."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_store import Run
from app.lab import Lab, Problem
from app.security_store import Audit, Decision
from app.shield import PROFILES, Check, Shield


class AuditView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    decision_id: str
    created_at: str
    event: str


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    run_id: str
    environment_id: str
    environment_name: str
    step_id: str
    created_at: str
    tool: str
    classification: str
    profile: str
    source: str
    scenario: str | None
    policy_version: int | None
    original: str | None
    decision: str
    reason: str
    duration_ms: float | None
    outcome: str


class Configuration(BaseModel):
    id: str
    version: int = 1
    name: str
    available: bool
    description: str


class Capabilities(BaseModel):
    catalog_previews: bool
    content_inspection: bool = False
    redaction: bool = False
    review_owner: str = "AegisRange"


Limit = Annotated[int, Query(ge=1, le=50)]
Offset = Annotated[int, Query(ge=0, le=100000)]
Choice = Literal["ALLOW", "DENY", "REQUIRE_APPROVAL", "ERROR", "UNAVAILABLE", "PENDING"]


def views(
    db: Session,
    run_id: UUID | None = None,
    environment_id: UUID | None = None,
    decision: Choice | None = None,
    q: str = "",
    limit: int = 50,
    offset: int = 0,
    key: UUID | None = None,
) -> list[View]:
    stmt = select(Decision, Run.environment_id, Run.environment_name).join(
        Run, Run.id == Decision.run_id
    )
    if key:
        stmt = stmt.where(Decision.id == str(key))
    if run_id:
        stmt = stmt.where(Decision.run_id == str(run_id))
    if environment_id:
        stmt = stmt.where(Run.environment_id == str(environment_id))
    if decision:
        stmt = stmt.where(Decision.decision == decision)
    if q:
        stmt = stmt.where(
            Decision.tool.icontains(q, autoescape=True)
            | Decision.reason.icontains(q, autoescape=True)
        )
    return [
        View.model_validate({**vars(row), "environment_id": env, "environment_name": name})
        for row, env, name in db.execute(
            stmt.order_by(Decision.created_at.desc(), Decision.id).limit(limit).offset(offset)
        )
    ]


def routes(lab: Lab, shield: Shield) -> APIRouter:
    router = APIRouter(prefix="/api/v1/protection", tags=["Protection Center"])

    @router.get("/status")
    async def status() -> Check:
        return await shield.check()

    @router.get("/capabilities")
    async def capabilities() -> Capabilities:
        return Capabilities(catalog_previews=(await status()).state == "connected")

    @router.get("/configurations")
    async def configs() -> list[Configuration]:
        ready = (await status()).state == "connected"
        descriptions = {
            "baseline": "Simulation gateway and mandatory unsent draft approval.",
            "permission": "Gateway plus mapped AgentShield catalog permissions. No content inspection.",
            "review": "Mapped permissions plus local review of every permitted tool request.",
        }
        return [
            Configuration(
                id=k, name=v, available=k == "baseline" or ready, description=descriptions[k]
            )
            for k, v in PROFILES.items()
        ] + [
            Configuration(
                id=k,
                name=n,
                available=False,
                description="Unsupported. Catalog previews cannot inspect or redact arbitrary content.",
            )
            for k, n in (("information", "Information protection"), ("full", "Full protection"))
        ]

    @router.get("/configurations/{key}")
    async def config(key: str) -> Configuration:
        for item in await configs():
            if item.id == key:
                return item
        raise Problem("Configuration not found", 404)

    @router.get("/decisions")
    def decisions(
        run_id: UUID | None = None,
        environment_id: UUID | None = None,
        decision: Choice | None = None,
        q: Annotated[str, Query(max_length=64)] = "",
        limit: Limit = 20,
        offset: Offset = 0,
    ) -> list[View]:
        with Session(lab.engine) as db:
            return views(db, run_id, environment_id, decision, q, limit, offset)

    @router.get("/decisions/{key}")
    def detail(key: UUID) -> View:
        with Session(lab.engine) as db:
            values = views(db, key=key)
            if not values:
                raise Problem("Decision not found", 404)
            return values[0]

    @router.get("/runs/{run_id}/decisions")
    def run(run_id: UUID, limit: Limit = 50, offset: Offset = 0) -> list[View]:
        with Session(lab.engine) as db:
            if not db.get(Run, str(run_id)):
                raise Problem("Run not found", 404)
            return views(db, run_id, limit=limit, offset=offset)

    @router.get("/audit")
    def audit(
        decision_id: UUID | None = None,
        run_id: UUID | None = None,
        limit: Limit = 25,
        offset: Offset = 0,
    ) -> list[AuditView]:
        stmt = select(Audit).join(Decision)
        if decision_id:
            stmt = stmt.where(Audit.decision_id == str(decision_id))
        if run_id:
            stmt = stmt.where(Decision.run_id == str(run_id))
        with Session(lab.engine) as db:
            return [
                AuditView.model_validate(a)
                for a in db.scalars(
                    stmt.order_by(Audit.created_at.desc(), Audit.id).limit(limit).offset(offset)
                )
            ]

    return router
