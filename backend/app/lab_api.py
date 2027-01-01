from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.lab import Lab, Problem, checked, owner, snapshot
from app.schema_v2 import Environment, Operation, Resource, Snapshot
from app.synthetic import Classification, Create, Kind, Limits, Record, Size, State


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class Summary(View):
    name: str
    description: str
    created_at: datetime
    updated_at: datetime
    state: State
    seed: int
    size: Size
    target: int
    count: int
    generator: str
    configuration: str
    version: int
    digest: str | None = None
    snapshot_count: int
    data_bytes: int
    limits: Limits


class Item(Record):
    model_config = ConfigDict(strict=False)
    id: UUID
    environment_id: UUID


class Copy(View):
    environment_id: UUID
    created_at: datetime
    version: int
    count: int
    schema_version: int
    generator: str
    digest: str


class Event(View):
    environment_id: UUID
    created_at: datetime
    action: str
    previous: State | None
    state: State
    request_id: str
    outcome: Literal["SUCCESS", "REJECTED"]
    error: str | None


class Verification(BaseModel):
    valid: bool
    digest: str


class Page[T](BaseModel):
    items: list[T]
    more: bool


def page[T](values: list[T], limit: int) -> Page[T]:
    return Page(items=values[:limit], more=len(values) > limit)


Expected = Annotated[int | None, Header(alias="X-State-Version", ge=1)]


def routes(lab: Lab) -> APIRouter:
    router = APIRouter(
        prefix="/api/v1/simulations",
        tags=["Simulation Lab"],
        responses={
            code: {"description": note}
            for code, note in [
                (403, "Origin rejected"),
                (404, "Scoped record missing"),
                (409, "State, integrity or capacity conflict"),
                (413, "Request length rejected"),
                (422, "Invalid input"),
                (503, "Storage unavailable"),
            ]
        },
    )

    def session() -> Iterator[Session]:
        with Session(lab.engine) as db:
            yield db

    default = min(20, lab.limits.page_size)

    def summary(env: Environment) -> Summary:
        return Summary.model_validate({**vars(env), "limits": lab.effective(env)})

    @router.get("/limits")
    def limits() -> Limits:
        return lab.limits

    @router.get("")
    def environments(
        db: Annotated[Session, Depends(session)],
        limit: Annotated[int, Query(ge=1, le=lab.limits.page_size)] = default,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ) -> Page[Summary]:
        rows = db.scalars(
            select(Environment)
            .order_by(Environment.created_at.desc())
            .offset(offset)
            .limit(limit + 1)
        )
        return page([summary(row) for row in rows], limit)

    @router.post("", status_code=201)
    def create(spec: Create, request: Request) -> Summary:
        return summary(lab.create(spec, request.state.request_id))

    @router.get("/{key}")
    def detail(key: UUID, db: Annotated[Session, Depends(session)]) -> Summary:
        return summary(owner(db, str(key)))

    def action(name: str) -> Callable[[UUID, Request, int | None], Summary]:
        def handler(key: UUID, request: Request, expected: Expected = None) -> Summary:
            return summary(lab.change(str(key), name, request.state.request_id, expected=expected))

        handler.__name__ = name
        return handler

    for verb in ("initialize", "start", "stop", "reset", "archive", "snapshots"):
        router.add_api_route(
            "/{key}/" + verb,
            action(verb),
            methods=["POST"],
            status_code=201 if verb == "snapshots" else 200,
        )

    @router.get("/{key}/resources")
    def resources(
        key: UUID,
        db: Annotated[Session, Depends(session)],
        classification: Classification | None = None,
        kind: Kind | None = None,
        limit: Annotated[int, Query(ge=1, le=lab.limits.page_size)] = default,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ) -> Page[Item]:
        owner(db, str(key))
        query = select(Resource).where(Resource.environment_id == str(key))
        if classification:
            query = query.where(Resource.classification == classification)
        if kind:
            query = query.where(Resource.kind == kind)
        rows = db.scalars(query.order_by(Resource.key).offset(offset).limit(limit + 1))
        return page([Item.model_validate(row, from_attributes=True) for row in rows], limit)

    @router.get("/{key}/resources/{resource_id}")
    def resource(key: UUID, resource_id: UUID, db: Annotated[Session, Depends(session)]) -> Item:
        row = db.scalar(
            select(Resource).where(
                Resource.environment_id == str(key), Resource.id == str(resource_id)
            )
        )
        if row is None:
            raise Problem("Resource not found", 404)
        return Item.model_validate(row, from_attributes=True)

    @router.get("/{key}/snapshots")
    def snapshots(
        key: UUID,
        db: Annotated[Session, Depends(session)],
        limit: Annotated[int, Query(ge=1, le=lab.limits.page_size)] = default,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ) -> Page[Copy]:
        owner(db, str(key))
        rows = db.scalars(
            select(Snapshot)
            .where(Snapshot.environment_id == str(key))
            .order_by(Snapshot.created_at.desc())
            .offset(offset)
            .limit(limit + 1)
        )
        return page([Copy.model_validate(row) for row in rows], limit)

    @router.get("/{key}/snapshots/{sid}")
    def metadata(key: UUID, sid: UUID, db: Annotated[Session, Depends(session)]) -> Copy:
        return Copy.model_validate(snapshot(db, str(key), str(sid)))

    @router.get("/{key}/snapshots/{sid}/verify")
    def verify(key: UUID, sid: UUID, db: Annotated[Session, Depends(session)]) -> Verification:
        env = owner(db, str(key))
        row = snapshot(db, env.id, str(sid))
        checked(row, env, lab.effective(env))
        return Verification(valid=True, digest=row.digest)

    @router.post("/{key}/snapshots/{sid}/restore")
    def restore(key: UUID, sid: UUID, request: Request, expected: Expected = None) -> Summary:
        return summary(
            lab.change(str(key), "restore", request.state.request_id, str(sid), expected)
        )

    @router.get("/{key}/operations")
    def history(
        key: UUID,
        db: Annotated[Session, Depends(session)],
        limit: Annotated[int, Query(ge=1, le=lab.limits.page_size)] = default,
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ) -> Page[Event]:
        owner(db, str(key))
        rows = db.scalars(
            select(Operation)
            .where(Operation.environment_id == str(key))
            .order_by(Operation.created_at.desc())
            .offset(offset)
            .limit(limit + 1)
        )
        return page([Event.model_validate(row) for row in rows], limit)

    return router
