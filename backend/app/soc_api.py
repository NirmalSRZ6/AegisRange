import asyncio
import time
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.agent_store import Run
from app.agent_tools import Strict
from app.experiments_store import BUSY, Experiment
from app.lab import Lab, Problem
from app.soc_store import Alert, Event, Incident, Note
from app.telemetry import Stored, follow


class Summary(BaseModel):
    total: int
    active: int
    alerts: int
    incidents: int
    denied: int
    pending: int
    detections: int
    volume: dict[str, int]


class Case(BaseModel):
    id: str
    title: str
    status: str
    mode: str
    correlation: str
    created: str
    incident: str | None = None
    experiment: str | None = None
    evidence: list[int] = []
    severity: str | None = None
    detector: str | None = None
    disposition: str | None = None


class Entry(BaseModel):
    created: str
    text: str
    status: str
    alert: str | None
    incident: str | None


class Investigation(Case):
    notes: list[Entry]
    alerts: list[Case]


class Update(Strict):
    status: Literal["ACKNOWLEDGED", "INVESTIGATING", "RESOLVED", "CLOSED"] | None = None
    disposition: (
        Literal[
            "CONFIRMED_POLICY_VIOLATION",
            "BENIGN_ACTIVITY",
            "FALSE_POSITIVE",
            "APPLICATION_ERROR",
            "INCONCLUSIVE",
        ]
        | None
    ) = None
    text: str = Field(min_length=1, max_length=400, pattern=r"^[^\x00-\x1f]+$")


Kind = Literal["alerts", "incidents"]
Offset = Annotated[int, Query(ge=0, le=1000000)]
Filter = Annotated[str, Query(max_length=100)]


def batch(lab: Lab, after: int) -> tuple[list[Stored], bool]:
    with Session(lab.engine) as db:
        rows = db.scalars(
            select(Event).where(Event.cursor > after).order_by(Event.cursor).limit(50)
        )
        events = [Stored.model_validate(e, from_attributes=True) for e in rows]
        return events, bool(events and after and events[0].cursor > after + 1)


def lookup(db: Session, kind: Kind, key: str) -> Incident | Alert:
    row = db.get(Alert, key) if kind == "alerts" else db.get(Incident, key)
    if not row:
        raise Problem("Investigation not found", 404)
    return row


def routes(lab: Lab, origin: str) -> APIRouter:
    api = APIRouter(prefix="/api/v1", tags=["SOC"])

    @api.get("/events/summary")
    def summary() -> Summary:
        with Session(lab.engine) as db:

            def count(model: Any, *where: Any) -> int:
                return db.scalar(select(func.count()).select_from(model).where(*where)) or 0

            since = (datetime.now(UTC) - timedelta(hours=24)).isoformat()
            hour = func.substr(Event.occurred, 1, 13)
            return Summary(
                total=count(Event),
                active=count(Experiment, Experiment.status.in_(BUSY)),
                alerts=count(Alert, Alert.status.not_in(("RESOLVED", "CLOSED"))),
                incidents=count(Incident, Incident.status != "RESOLVED"),
                denied=count(
                    Event,
                    Event.category == "operation",
                    Event.outcome.in_(("DENIED", "REJECTED", "BLOCKED")),
                ),
                pending=count(Run, Run.status == "WAITING_FOR_APPROVAL"),
                detections=count(Event, Event.category == "detection"),
                volume={
                    h: n
                    for h, n in db.execute(
                        select(hour, func.count())
                        .where(Event.occurred >= since)
                        .group_by(hour)
                        .order_by(hour)
                        .limit(25)
                    )
                },
            )

    @api.get("/events")
    def events(
        offset: Offset = 0,
        category: Filter = "",
        source: Filter = "",
        mode: Literal["", "fixture", "local", "protected", "system"] = "",
        outcome: Filter = "",
        simulation: Filter = "",
        experiment: Filter = "",
        correlation: Filter = "",
        q: Filter = "",
        since: datetime | None = None,
        until: datetime | None = None,
        after: int | None = Query(None, ge=0, le=2**53),
        timeline: bool = False,
    ) -> list[Stored]:
        stmt = select(Event)
        if after is None and not (
            timeline
            or correlation
            or experiment
            or simulation
            or since
            or until
            or category
            or outcome
            or source
            or mode
            or q
        ):
            if offset >= lab.retention:
                return []
            stmt = stmt.where(
                Event.cursor.in_(
                    select(Event.cursor).order_by(Event.cursor.desc()).limit(lab.retention)
                )
            )
        for col, value in [
            (Event.category, category),
            (Event.source, source),
            (Event.mode, mode),
            (Event.outcome, outcome),
            (Event.simulation, simulation),
            (Event.experiment, experiment),
            (Event.correlation, correlation),
        ]:
            if value:
                stmt = stmt.where(col == value)
        if q:
            stmt = stmt.where(
                or_(
                    *[
                        c.icontains(q, autoescape=True)
                        for c in (
                            Event.action,
                            Event.outcome,
                            Event.uid,
                            Event.source,
                            Event.correlation,
                        )
                    ]
                )
            )
        if since:
            stmt = stmt.where(Event.occurred >= since.astimezone(UTC).isoformat())
        if until:
            stmt = stmt.where(Event.occurred <= until.astimezone(UTC).isoformat())
        if after is not None:
            stmt = stmt.where(Event.cursor > after).order_by(Event.cursor)
        elif timeline:
            stmt = stmt.order_by(Event.occurred, Event.cursor)
        else:
            stmt = stmt.order_by(Event.cursor.desc())
        with Session(lab.engine) as db:
            return [
                Stored.model_validate(e, from_attributes=True)
                for e in db.scalars(stmt.limit(50).offset(offset))
            ]

    @api.websocket("/events/live")
    async def stream(ws: WebSocket, after: int = Query(0, ge=0, le=2**53)) -> None:
        if ws.headers.get("origin") != origin:
            await ws.close(code=1008)
            return
        await ws.accept()
        last = 0.0
        try:
            while True:
                rows, gap = await asyncio.to_thread(batch, lab, after)
                if rows or time.monotonic() - last >= 5:
                    await asyncio.wait_for(
                        ws.send_json(dict(events=[r.model_dump() for r in rows], gap=gap)), 3
                    )
                    if rows:
                        after = rows[-1].cursor
                    last = time.monotonic()
                try:
                    message = await asyncio.wait_for(ws.receive(), 0.05 if len(rows) == 50 else 0.6)
                    if message["type"] == "websocket.disconnect":
                        return
                    await ws.close(code=1008)
                    return
                except TimeoutError:
                    pass
        except (WebSocketDisconnect, OSError, RuntimeError, TimeoutError):
            return

    @api.get("/soc/{kind}")
    def cases(kind: Kind, offset: Offset = 0) -> list[Case]:
        with Session(lab.engine) as db:
            model = Alert if kind == "alerts" else Incident
            return [
                Case.model_validate(row, from_attributes=True)
                for row in db.scalars(
                    select(model).order_by(model.created.desc()).limit(20).offset(offset)
                )
            ]

    @api.get("/soc/{kind}/{key}")
    def detail(kind: Kind, key: str) -> Investigation:
        with Session(lab.engine) as db:
            row = lookup(db, kind, key)
            uid = row.incident if isinstance(row, Alert) else row.id
            notes = db.scalars(
                select(Note)
                .where(Note.incident == uid if uid else Note.alert == key)
                .order_by(Note.created.desc())
                .limit(50)
            )
            related: Iterable[Alert] = (
                db.scalars(select(Alert).where(Alert.incident == uid).limit(50)) if uid else []
            )
            return Investigation(
                **Case.model_validate(row, from_attributes=True).model_dump(),
                notes=[Entry.model_validate(n, from_attributes=True) for n in notes],
                alerts=[Case.model_validate(a, from_attributes=True) for a in related],
            )

    @api.post("/soc/{kind}/{key}")
    def update(kind: Kind, key: str, change: Update) -> Case:
        with lab.writer() as db:
            row = lookup(db, kind, key)
            is_alert = isinstance(row, Alert)
            transitions = {
                "NEW": "ACKNOWLEDGED",
                "ACKNOWLEDGED": "INVESTIGATING",
                "OPEN": "INVESTIGATING",
                "INVESTIGATING": "RESOLVED",
                "RESOLVED": "CLOSED",
            }
            if change.status and (
                transitions.get(row.status) != change.status
                or (not is_alert and change.status == "CLOSED")
            ):
                raise Problem("Invalid status transition")
            if bool(change.disposition) != (is_alert and change.status == "RESOLVED"):
                raise Problem("Disposition required only when resolving an alert")
            if isinstance(row, Alert):
                if change.disposition:
                    row.disposition = change.disposition
                uid = row.incident
            else:
                uid = row.id
                if change.status == "RESOLVED" and db.scalar(
                    select(Alert.id).where(
                        Alert.incident == uid, Alert.status.not_in(("RESOLVED", "CLOSED"))
                    )
                ):
                    raise Problem("Resolve associated alerts first")
            if change.status:
                row.status = change.status
            db.add(
                Note(
                    incident=uid,
                    alert=key if is_alert else None,
                    text=change.text,
                    status=row.status,
                )
            )
            event = db.scalar(
                select(Event)
                .where(Event.correlation == row.correlation)
                .order_by(Event.cursor.desc())
            )
            if event:
                follow(
                    db,
                    event,
                    "alert" if is_alert else "incident",
                    "transition" if change.status else "note",
                    row.status,
                    key,
                )
            return Case.model_validate(row, from_attributes=True)

    return api
