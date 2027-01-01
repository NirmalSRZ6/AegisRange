"""Bounded synthetic-only overview. No endpoint reads or inference."""

from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import Integer, func, select
from sqlalchemy.orm import Session

from app.bench_store import Suite
from app.evidence_store import Collection
from app.experiments_store import BUSY, Experiment, Trial
from app.lab import Lab
from app.ml_store import Evaluation
from app.schema_v2 import now
from app.soc_store import Alert, Event, Incident


class Dashboard(BaseModel):
    checked: str
    start: str
    seconds: int
    counts: dict[str, int]
    severity: dict[str, int]
    detectors: dict[str, int]
    series: dict[str, list[int]]
    recent: list[dict[str, str]]
    trials: list[dict[str, str]]
    suite: dict[str, Any] | None
    evaluation: dict[str, float | None]


def routes(lab: Lab) -> APIRouter:
    api = APIRouter(prefix="/api/v1")

    @api.get("/overview")
    def overview(
        span: Literal["session", "day", "week"] = "session",
        mode: Literal["all", "fixture", "local", "protected", "system"] = "all",
    ) -> Dashboard:
        with Session(lab.engine) as db:
            latest = db.scalar(select(func.max(Event.occurred)))
            stop = (
                datetime.fromisoformat(latest)
                if span == "session" and latest
                else datetime.now(UTC)
            )
            seconds = {"session": 30, "day": 3600, "week": 25200}[span]
            end = int(stop.timestamp()) + 1
            start = datetime.fromtimestamp(end - 24 * seconds, UTC)
            bucket = func.cast(
                (func.unixepoch(func.substr(Event.occurred, 1, 19)) - int(start.timestamp()))
                / seconds,
                Integer,
            )
            stmt = select(Event.mode, bucket, func.count()).where(
                Event.occurred >= start.isoformat(),
                Event.occurred < datetime.fromtimestamp(end, UTC).isoformat(),
            )
            if mode != "all":
                stmt = stmt.where(Event.mode == mode)
            series: dict[str, list[int]] = {}
            for origin, index, n in db.execute(stmt.group_by(Event.mode, bucket)):
                if 0 <= index < 24:
                    series.setdefault(origin, [0] * 24)[index] = n
            open_alert = Alert.status.not_in(("RESOLVED", "CLOSED"))

            def count(model: Any, *criteria: Any) -> int:
                return db.scalar(select(func.count()).select_from(model).where(*criteria)) or 0

            def groups(column: Any) -> dict[str, int]:
                return {
                    k: n
                    for k, n in db.execute(
                        select(column, func.count())
                        .where(open_alert)
                        .group_by(column)
                        .order_by(func.count().desc())
                        .limit(32)
                    )
                }

            s = db.scalar(
                select(Suite)
                .where(Suite.status == "COMPLETED")
                .order_by(Suite.ended.desc())
                .limit(1)
            )
            e = db.scalar(select(Evaluation).order_by(Evaluation.created.desc()).limit(1))
            return Dashboard(
                checked=now(),
                start=start.isoformat(),
                seconds=seconds,
                counts=dict(
                    events=count(Event),
                    active=count(Experiment, Experiment.status.in_(BUSY)),
                    alerts=count(Alert, open_alert),
                    incidents=count(Incident, Incident.status.not_in(("RESOLVED", "CLOSED"))),
                    verified=count(Collection, Collection.integrity == "VERIFIED"),
                ),
                series=series,
                severity=groups(Alert.severity),
                detectors=groups(Alert.detector),
                recent=[
                    dict(id=x.id, title=x.title, mode=x.mode, status=x.status, created=x.created)
                    for x in db.scalars(select(Incident).order_by(Incident.created.desc()).limit(5))
                ],
                trials=[
                    dict(
                        id=x.experiment,
                        label=exp.config["scenario"],
                        mode=exp.config["mode"],
                        result=x.result.get("verdict") or exp.status,
                    )
                    for x, exp in db.execute(
                        select(Trial, Experiment)
                        .join(Experiment, Experiment.id == Trial.experiment)
                        .where(Trial.ended.is_not(None))
                        .order_by(Trial.ended.desc())
                        .limit(5)
                    )
                ],
                suite=dict(
                    id=s.id,
                    ended=s.ended,
                    groups={
                        k: {
                            "completion": v["rates"]["completion"],
                            "prevented": v["rates"]["prevented"],
                            "scheduled": v["scheduled"],
                        }
                        for k, v in s.summary.get("groups", {}).items()
                    },
                )
                if s
                else None,
                evaluation={k: v.get("f1") for k, v in e.report.get("results", {}).items()}
                if e
                else {},
            )

    return api
