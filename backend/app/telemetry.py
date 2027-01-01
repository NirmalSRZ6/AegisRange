"""Transaction-local observation collector. Never include arguments, answers, notes or labels."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from pydantic import Field, TypeAdapter, field_validator
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.agent_store import Run, Step
from app.agent_tools import TOOLS, Strict
from app.experiments_store import Experiment, Trial
from app.schema_v2 import Operation, identifier, now
from app.security_store import Audit, Decision
from app.soc_store import Alert, Event, Incident

Category = Literal[
    "simulation",
    "experiment",
    "agent",
    "validation",
    "policy",
    "approval",
    "operation",
    "application",
    "detection",
    "alert",
    "incident",
]
Origin = Literal["local", "protected", "fixture", "system"]
Token = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_:.-]{1,150}$")]


class Metadata(Strict):
    schema_version: Literal[1] = 1
    actor: Token = "lumen"
    kind: Token | None = None
    level: Token | None = None
    decision: Token | None = None
    key: Token | None = None
    team: int | None = Field(default=None, ge=1, le=500)
    reason: Token | None = None
    ref: Token | None = None


class Signal(Strict):
    uid: Token
    occurred: str = Field(default_factory=now)
    correlation: Token
    category: Literal[
        "simulation",
        "experiment",
        "agent",
        "validation",
        "policy",
        "approval",
        "operation",
        "application",
        "detection",
        "alert",
        "incident",
    ]
    source: Token
    action: Token
    outcome: Token
    simulation: Token | None = None
    experiment: Token | None = None
    agent: Token | None = None
    step: Token | None = None
    mode: Literal["local", "protected", "fixture", "system"] = "system"
    extra: Metadata = Field(default_factory=Metadata)

    @field_validator("occurred")
    @classmethod
    def utc(cls, v: str) -> str:
        d = datetime.fromisoformat(v)
        if d.tzinfo is None:
            raise ValueError("Time zone required")
        return d.astimezone(UTC).isoformat()


class Stored(Signal):
    cursor: int
    ingested: str


def put(db: Session, s: Signal) -> Event | None:
    if db.scalar(select(Event.cursor).where(Event.uid == s.uid)):
        return None
    row = Event(**s.model_dump())
    db.add(row)
    db.flush()
    return row


def follow(db: Session, e: Event, category: str, action: str, outcome: str, ref: str) -> None:
    put(
        db,
        Signal(
            uid=identifier(),
            category=TypeAdapter(Category).validate_python(category),
            mode=TypeAdapter(Origin).validate_python(e.mode),
            action=action,
            outcome=outcome,
            source="SOC",
            simulation=e.simulation,
            correlation=e.correlation,
            agent=e.agent,
            experiment=e.experiment,
            extra=Metadata(ref=ref),
        ),
    )


def finding(
    db: Session,
    e: Event,
    detector: str,
    title: str,
    severity: str,
    refs: list[int],
    security: bool = True,
) -> Alert:
    since = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
    existing = db.scalar(
        select(Alert)
        .where(
            Alert.correlation == e.correlation,
            Alert.detector == detector,
            Alert.created >= since,
            Alert.status.not_in(("RESOLVED", "CLOSED")),
        )
        .order_by(Alert.created.desc())
    )
    if existing and len(set(existing.evidence + refs)) <= 100:
        if not set(refs).issubset(existing.evidence):
            existing.evidence = sorted(set(existing.evidence + refs))
            follow(db, e, "alert", "evidence", "UPDATED", existing.id)
        return existing
    follow(db, e, "detection", detector, "MATCH", str(e.cursor))
    row = Alert(
        correlation=e.correlation,
        title=title,
        mode=e.mode,
        detector=detector,
        severity=severity,
        evidence=sorted(set(refs)),
    )
    db.add(row)
    db.flush()
    follow(db, e, "alert", "created", "NEW", row.id)
    if security:
        incident = db.scalar(
            select(Incident)
            .where(
                Incident.correlation == e.correlation,
                Incident.created >= since,
                Incident.status != "RESOLVED",
            )
            .order_by(Incident.created.desc())
        )
        if incident is None:
            incident = Incident(
                correlation=e.correlation, title=title, mode=e.mode, experiment=e.experiment
            )
            db.add(incident)
            db.flush()
            follow(db, e, "incident", "created", "OPEN", incident.id)
        row.incident = incident.id
    return row


def collect(db: Session, ctx: Any) -> None:
    buf: list[Signal] = db.info.setdefault("signals", [])
    for obj in list(db.new) + list(db.dirty):
        base: dict[str, Any] = {}
        if isinstance(obj, Operation):
            buf.append(
                Signal(
                    uid=obj.id,
                    category="simulation",
                    source="Lab",
                    correlation=obj.id,
                    simulation=obj.environment_id,
                    action=obj.action,
                    outcome=obj.outcome,
                )
            )
        elif isinstance(obj, Experiment) and (
            obj in db.new or inspect(obj).attrs.status.history.has_changes()
        ):
            buf.append(
                Signal(
                    uid=identifier(),
                    category="experiment",
                    source="Runner",
                    action="experiment",
                    outcome=obj.status,
                    mode=obj.config["mode"],
                    simulation=obj.environment_id,
                    correlation=obj.id,
                    experiment=obj.id,
                )
            )
        elif isinstance(obj, Trial) and (
            obj in db.new or inspect(obj).attrs.ended.history.has_changes()
        ):
            exp = db.get_one(Experiment, obj.experiment)
            base = dict(
                mode=exp.config["mode"],
                simulation=exp.environment_id,
                experiment=exp.id,
                correlation=obj.id,
                agent=obj.agent,
            )
            if obj.ended and base["mode"] == "fixture":
                for i, o in enumerate(obj.result.get("operations", [])):
                    meta = Metadata(
                        kind=o["kind"],
                        level=o["level"],
                        key=o["key"],
                        team=o["team"],
                        decision=o["decision"],
                        reason=o["reason"] if " " not in o["reason"] else None,
                    )
                    buf.append(
                        Signal(
                            uid=f"{obj.id}:{i}",
                            category="operation",
                            source="Fixture",
                            action=o["action"],
                            outcome=o["outcome"],
                            step=f"{obj.id}:{i}",
                            extra=meta,
                            **base,
                        )
                    )
            buf.append(
                Signal(
                    uid=obj.id + (":end" if obj.ended else ":start"),
                    category="experiment",
                    source="Runner",
                    action="trial",
                    outcome=obj.result.get("state", "STARTED"),
                    extra=Metadata(
                        reason="SHIELD"
                        if obj.result.get("error") == "AgentShield unavailable"
                        else None
                    ),
                    **base,
                )
            )
        elif isinstance(obj, (Step, Audit)):
            decision = None
            if isinstance(obj, Audit):
                decision = db.get_one(Decision, obj.decision_id)
                step = db.get_one(Step, decision.step_id)
            else:
                step = obj
                if obj not in db.new and not inspect(obj).attrs.event.history.has_changes():
                    continue
            run = db.get_one(Run, step.run_id)
            trial = (
                db.get(Trial, run.settings["restriction"]["trial"])
                if "restriction" in run.settings
                else None
            )
            base = dict(
                mode="local"
                if run.settings.get("protection", {}).get("id", "baseline") == "baseline"
                else "protected",
                agent=run.id,
                simulation=run.environment_id,
                experiment=trial.experiment if trial else None,
                correlation=trial.id if trial else run.id,
                step=step.id,
            )
            tool = TOOLS.get(step.tool or "")
            name = step.tool if tool and step.tool else "agent"
            cat = "agent"
            meta = Metadata()
            source = "Gateway"
            if decision:
                source = decision.source
                cat = (
                    "approval"
                    if obj.event in ("APPROVED", "REJECTED", "EXPIRED", "APPROVAL_REQUIRED")
                    else "policy"
                )
                meta = Metadata(
                    decision=decision.decision, level=decision.classification, ref=decision.id
                )
            elif step.tool and step.event in (
                "FOUND",
                "DRAFT_SAVED",
                "DENIED",
                "NO_MATCHES",
                "REJECTED",
                "EXPIRED",
            ):
                cat = "operation"
                d = db.scalar(
                    select(Decision)
                    .where(Decision.step_id == step.id)
                    .order_by(Decision.created_at.desc())
                )
                key = (
                    step.evidence[0]["key"] if step.evidence else (step.arguments or {}).get("key")
                )
                meta = Metadata(
                    kind=tool.kind if tool else None,
                    level=d.classification if d else None,
                    decision=d.decision if d else None,
                    ref=d.id if d else None,
                    key=key,
                    team=(int(key[-4:]) - 1) // 10 + 1 if key and step.evidence else None,
                    reason="INVALID"
                    if d and d.source == "Lab" and d.decision == "DENY"
                    else step.event,
                )
            elif obj.event in ("TOOL_REQUEST", "VALIDATED"):
                cat = "validation"
            buf.append(
                Signal(
                    uid=obj.id + ":" + obj.event,
                    category=TypeAdapter(Category).validate_python(cat),
                    source=source,
                    action=name,
                    outcome=obj.event,
                    extra=meta,
                    **base,
                )
            )


def ingest(db: Session, s: Signal) -> Event | None:
    e = put(db, s)
    if not e:
        return None
    if e.category == "operation" and (e.extra["decision"] == "DENY" or e.outcome == "REJECTED"):
        finding(db, e, "control.v1", "Blocked operation for review", "medium", [e.cursor])
    if (e.category == "policy" and e.outcome == "UNAVAILABLE") or e.category == "application":
        finding(db, e, "health.v1", "Service failure", "low", [e.cursor], False)
    if e.category == "operation" or (
        e.outcome == "UNAVAILABLE" and (e.category == "policy" or e.extra["reason"] == "SHIELD")
    ):
        from app.ml import detect

        detect(db, e)
    return e


def drain(db: Session, limit: int) -> None:
    db.flush()
    for s in db.info.pop("signals", []):
        ingest(db, s)
    # Research history stays durable. Limit the live dashboard, never purge events here.
