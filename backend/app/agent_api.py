from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_store import Run, State, Step
from app.agent_tools import TOOLS, Output
from app.controller import Controller, get_run
from app.ollama import Model, Status
from app.protection_api import View, views
from app.shield import Profile


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    environment_id: UUID
    protection: Profile = "baseline"
    task: str = Field(min_length=1, max_length=600, pattern=r"^[^\x00-\x08\x0b-\x1f]*$")


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    step_id: UUID
    token: str = Field(pattern=r"^[0-9a-f]{64}$")


class Summary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    environment_id: UUID
    environment_name: str
    version: int
    model: str
    model_id: str | None
    settings: dict[str, Any]
    task: str
    status: State
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    deadline: datetime
    answer: str | None
    error: str | None


class Event(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    position: int
    created_at: datetime
    event: str
    tool: str | None
    arguments: dict[str, Any] | None
    evidence: list[dict[str, str]]
    duration_ms: float | None
    metrics: dict[str, float | int] | None
    expires_at: datetime | None
    approval: str | None


class Detail(Summary):
    steps: list[Event]
    decisions: list[View]


def agent_routes(manager: Controller) -> APIRouter:
    router = APIRouter(prefix="/api/v1/agent", tags=["Agent Workspace"])

    @router.get("/status")
    async def status() -> Status:
        return await manager.client.status()

    @router.get("/models")
    async def models() -> list[Model]:
        return (await manager.client.status()).models

    @router.get("/tools")
    def tools() -> list[dict[str, Any]]:
        return [
            dict(
                name=name,
                description=tool.description,
                write=tool.write,
                input=tool.schema.model_json_schema(),
                output=Output.model_json_schema(),
            )
            for name, tool in TOOLS.items()
        ]

    @router.post("/runs", status_code=202)
    async def submit(body: Task) -> Summary:
        return Summary.model_validate(
            manager.submit(str(body.environment_id), body.task, body.protection)
        )

    @router.get("/runs")
    def history(
        environment_id: UUID | None = None,
        status: State | None = None,
        limit: Annotated[int, Query(ge=1, le=25)] = 10,
        offset: Annotated[int, Query(ge=0, le=100000)] = 0,
    ) -> list[Summary]:
        stmt = select(Run)
        if environment_id:
            stmt = stmt.where(Run.environment_id == str(environment_id))
        if status:
            stmt = stmt.where(Run.status == status)
        with Session(manager.lab.engine) as db:
            return [
                Summary.model_validate(r)
                for r in db.scalars(
                    stmt.order_by(Run.created_at.desc()).limit(limit).offset(offset)
                )
            ]

    @router.get("/runs/{key}")
    def detail(key: UUID) -> Detail:
        with Session(manager.lab.engine) as db:
            run = get_run(db, str(key))
            steps = [
                Event.model_validate(s)
                for s in db.scalars(
                    select(Step).where(Step.run_id == run.id).order_by(Step.position)
                )
            ]
            return Detail(
                **Summary.model_validate(run).model_dump(), steps=steps, decisions=views(db, key)
            )

    @router.get("/runs/{key}/steps")
    def events(key: UUID) -> list[Event]:
        return detail(key).steps

    @router.post("/runs/{key}/cancel")
    async def cancel(key: UUID) -> Summary:
        return Summary.model_validate(manager.cancel(str(key)))

    @router.post("/runs/{key}/approve")
    async def approve(key: UUID, body: Decision) -> Summary:
        return Summary.model_validate(manager.decide(str(key), str(body.step_id), body.token, True))

    @router.post("/runs/{key}/reject")
    async def reject(key: UUID, body: Decision) -> Summary:
        return Summary.model_validate(
            manager.decide(str(key), str(body.step_id), body.token, False)
        )

    return router
