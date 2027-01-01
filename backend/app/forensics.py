"""Collect a minimal incident or experiment projection in one SQLite transaction."""

import hashlib
import io
import zipfile
from typing import Any, Literal

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_store import Run, Step
from app.agent_tools import TOOLS, Strict
from app.bench_store import Attempt
from app.evidence_store import Collection, Custody, Item
from app.experiments_store import Experiment
from app.integrity import Body, Entry, Manifest, canonical, checksum, verify
from app.lab import Lab, Problem
from app.ml_store import Detection
from app.reports import download, pdf, table
from app.schema_v2 import identifier, now
from app.security_store import Decision
from app.soc_store import Alert, Event, Incident, Note


class Scope(Strict):
    kind: Literal["incident", "experiment"]
    key: str = Field(min_length=36, max_length=36)


class Text(Strict):
    note: str = Field(min_length=1, max_length=300, pattern=r"^[^\x00-\x1f]+$")


class Card(BaseModel):
    id: str
    created: str
    mode: str
    incident: str | None
    experiment: str | None
    integrity: str
    checksum: str


class Detail(Card):
    manifest: dict[str, Any]
    items: list[dict[str, Any]]


class Action(BaseModel):
    id: str
    created: str
    action: str
    actor: str = "Local application operator"
    result: str
    reference: str | None
    note: str | None
    collection: str


class Check(BaseModel):
    status: str
    item: str | None


def record(
    db: Session,
    c: Collection,
    action: str,
    status: str = "RECORDED",
    ref: str | None = None,
    note: str | None = None,
) -> None:
    db.add(
        Custody(
            collection=c.id, created=now(), action=action, result=status, reference=ref, note=note
        )
    )


def get(db: Session, key: str) -> Collection:
    c = db.get(Collection, key)
    if not c:
        raise Problem("Collection not found", 404)
    return c


def stored(db: Session, c: Collection) -> list[Item]:
    return list(
        db.scalars(
            select(Item).where(Item.collection == c.id).order_by(Item.occurred, Item.id).limit(501)
        )
    )


def detail(db: Session, c: Collection) -> Detail:
    records = [
        dict(**x.body, digest=x.checksum, bytes=len(canonical(x.body))) for x in stored(db, c)
    ]
    records.sort(key=lambda x: (x["occurred"], x["data"].get("cursor", 0), x["id"]))
    return Detail(
        **Card.model_validate(c, from_attributes=True).model_dump(),
        items=records,
        manifest=c.manifest,
    )


def integrity(db: Session, c: Collection, one: str | None = None) -> str:
    items = stored(db, c)
    result = verify(c.manifest, c.checksum, {x.id: x.body for x in items}, one)
    if result in ("VERIFIED", "INCOMPLETE"):
        if (
            any(
                c.manifest.get(k) != getattr(c, k)
                for k in ("created", "mode", "experiment", "incident")
            )
            or c.manifest["collection"] != c.id
        ):
            return "MODIFIED"
        if any(
            (not one or x.id == one)
            and (
                x.kind != x.body["kind"]
                or x.occurred != x.body["occurred"]
                or x.checksum != checksum(x.body)
            )
            for x in items
        ):
            return "MODIFIED"
    return result


def capture(db: Session, target: Scope) -> Collection:
    incident = db.get(Incident, target.key) if target.kind == "incident" else None
    if target.kind == "incident" and not incident:
        raise Problem("Incident not found", 404)
    exp = (
        db.get(Experiment, target.key)
        if not incident
        else db.get(Experiment, incident.experiment)
        if incident.experiment
        else None
    )
    if not exp and not incident:
        raise Problem("Experiment not found", 404)
    c = Collection(
        id=identifier(),
        created=now(),
        incident=incident.id if incident else None,
        experiment=exp.id if exp else None,
        mode=incident.mode if incident else exp.config["mode"] if exp else "system",
    )
    entries: list[Entry] = []
    payloads = []
    gaps: list[str] = []

    def add(kind: str, source: str, key: str, ts: str, /, **data: Any) -> None:
        body = Body(
            id=identifier(),
            collection=c.id,
            incident=c.incident,
            collected=c.created,
            occurred=ts,
            kind=kind,
            record=key,
            source=source,
            data=data,
        ).model_dump()
        size = len(canonical(body))
        if size > 65536 or len(entries) >= 500:
            raise Problem("Collection exceeds the bounded scope")
        sha = checksum(body)
        entries.append(Entry(id=body["id"], digest=sha, size=size))
        payloads.append(
            Item(id=body["id"], collection=c.id, occurred=ts, kind=kind, body=body, checksum=sha)
        )

    if incident:
        add(
            "case",
            "SOC",
            incident.id,
            incident.created,
            status=incident.status,
            correlation=incident.correlation,
        )
    if exp:
        cfg = exp.config
        add(
            "snapshot",
            "Runner",
            exp.id,
            exp.created,
            simulation=exp.environment_id,
            revision=exp.revision,
            digest=cfg["digest"],
            seed=cfg["seed"],
            generator=cfg["generator"],
            profile=cfg["profile"],
            version=cfg["version"],
            scenario=cfg["scenario"],
            status=exp.status,
        )
        for attempt in db.scalars(select(Attempt).where(Attempt.experiment == exp.id).limit(5)):
            add(
                "benchmark",
                "Scheduler",
                attempt.id,
                attempt.started or exp.created,
                suite=attempt.suite,
                profile=attempt.profile,
                position=attempt.position,
            )
        if exp.status != "COMPLETED":
            gaps.append("Experiment is " + exp.status)
    pred = (
        Event.correlation == incident.correlation if incident else Event.experiment == c.experiment
    )
    events = list(
        db.scalars(select(Event).where(pred).order_by(Event.occurred, Event.cursor).limit(321))
    )
    if len(events) > 320:
        raise Problem("Select a narrower incident")
    if not events:
        gaps.append("No retained events in scope")
    agents = {e.agent for e in events if e.agent}
    groups = {e.correlation for e in events}
    if incident:
        groups.add(incident.correlation)
    for e in events:
        add(
            e.category,
            e.source,
            e.uid,
            e.occurred,
            cursor=e.cursor,
            action=e.action,
            outcome=e.outcome,
            correlation=e.correlation,
            agent=e.agent,
            step=e.step,
            experiment=e.experiment,
            simulation=e.simulation,
            **e.extra,
        )
    cursors = {e.cursor for e in events}
    if len(agents) > 5:
        raise Problem("Too many agent runs")
    for run in db.scalars(select(Run).where(Run.id.in_(agents))):
        add(
            "run",
            "Agent",
            run.id,
            run.created_at,
            model=run.model,
            model_version=run.model_id,
            status=run.status,
        )
        for s in db.scalars(
            select(Step).where(Step.run_id == run.id).order_by(Step.position).limit(96)
        ):
            if not s.tool:
                continue
            add(
                "invocation",
                "Gateway",
                s.id,
                s.created_at,
                agent=run.id,
                tool=s.tool if s.tool in TOOLS else "unknown",
                terminal=s.event,
                resources=[v["key"] for v in s.evidence],
            )
        for d in db.scalars(select(Decision).where(Decision.run_id == run.id).limit(24)):
            add(
                "decision",
                d.source,
                d.id,
                d.created_at,
                step=d.step_id,
                decision=d.decision,
                level=d.classification,
                version=d.policy_version,
                profile=d.profile,
                outcome=d.outcome,
            )
    for a in db.scalars(
        select(Alert)
        .where(Alert.incident == incident.id if incident else Alert.correlation.in_(groups))
        .limit(64)
    ):
        add(
            "alert_record",
            "SOC",
            a.id,
            a.created,
            status=a.status,
            detector=a.detector,
            severity=a.severity,
            evidence=a.evidence,
            incident_ref=a.incident,
        )
        if not set(a.evidence) <= cursors:
            gaps.append("Alert references missing events")
    if incident:
        for note in db.scalars(
            select(Note).where(Note.incident == incident.id).order_by(Note.created.desc()).limit(51)
        ):
            add("review", "SOC", note.id, note.created, status=note.status, alert=note.alert)
    for score in db.scalars(select(Detection).where(Detection.correlation.in_(groups)).limit(64)):
        r = score.result
        add(
            "finding",
            "Detector",
            score.id,
            score.created,
            model=score.model,
            rules=[h["id"] for h in r["hits"]],
            score=r["score"],
            threshold=r["threshold"],
            status=r.get("status", "legacy"),
            evidence=score.evidence,
        )
        if not set(score.evidence) <= cursors:
            gaps.append("Detection references missing events")
    if len(entries) >= 500:
        gaps.append("Collection reached the item limit")
    for category, cap in (("review", 51), ("alert_record", 64), ("finding", 64), ("benchmark", 5)):
        if sum(x.kind == category for x in payloads) >= cap:
            gaps.append(f"{category} capture limit reached")
    if not entries:
        raise Problem("Empty evidence")
    c.manifest = Manifest(
        version="manifest-1",
        collection=c.id,
        incident=c.incident,
        experiment=c.experiment,
        created=c.created,
        mode=c.mode,
        gaps=sorted(set(gaps)),
        entries=entries,
    ).model_dump()
    c.checksum = checksum(c.manifest)
    db.add(c)
    db.flush()
    db.add_all(payloads)
    record(db, c, "COLLECTED")
    return c


def history(db: Session, key: str, offset: int = 0, limit: int = 50) -> list[Action]:
    return [
        Action.model_validate(n, from_attributes=True)
        for n in db.scalars(
            select(Custody)
            .where(Custody.collection == key)
            .order_by(Custody.created.desc(), Custody.id)
            .offset(offset)
            .limit(limit)
        )
    ]


def timeline(items: list[dict[str, Any]]) -> bytes:
    return table(
        [
            [
                "UTC",
                "evidence",
                "source",
                "kind",
                "record",
                "action",
                "outcome",
                "decision",
                "correlation",
            ],
            *[
                [
                    x["occurred"],
                    x["id"],
                    x["source"],
                    x["kind"],
                    x["record"],
                    *[x["data"].get(k) for k in ("action", "outcome", "decision", "correlation")],
                ]
                for x in items
            ],
        ]
    )


def render(d: Detail, extra: list[tuple[str, list[str]]] | None = None) -> bytes:
    lines = []
    for i in d.items:
        data = i["data"]
        lines.append(
            f"{i['occurred']}  {i['source']} / {i['kind']}  {data.get('action', '')} {data.get('outcome', '')} {data.get('decision') or ''} {data.get('key') or ''} {data.get('rules', '')} | {i['id']}"
        )
    return pdf(
        "Forensic reconstruction",
        d.id,
        [
            (
                "Preserved scope",
                [
                    f"{d.created} | {d.mode} | {len(lines)} items | {d.integrity}",
                    f"Incident {d.incident or 'N/A'} | Experiment {d.experiment or 'N/A'}",
                    f"Manifest SHA-256 {d.checksum}",
                    *d.manifest.get("gaps", []),
                    "Recorded timestamps only. Equal timestamps have uncertain order. Snapshot fields show state at collection. Correlation does not prove cause. Local integrity is not legal authentication.",
                ],
            ),
            *(extra or []),
            ("Timeline and evidence references", lines),
        ],
    )


def archive(d: Detail, actions: list[Action]) -> bytes:
    files = {
        "manifest.json": canonical(dict(manifest=d.manifest, checksum=d.checksum)),
        "items.json": canonical(
            {i["id"]: {k: v for k, v in i.items() if k not in ("digest", "bytes")} for i in d.items}
        ),
        "timeline.csv": timeline(d.items),
        "custody.json": canonical([a.model_dump() for a in actions]),
        "instructions.txt": b"From the trusted AegisRange backend run python -m app.verify_package case.zip. Compare the root digest to an independent record. Local copies are not tamper proof. Custody contains up to 200 latest actions.",
    }
    files["index.json"] = canonical({k: hashlib.sha256(v).hexdigest() for k, v in files.items()})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zipout:
        for name, b in files.items():
            zipout.writestr(name, b)
    return buf.getvalue()


def routes(lab: Lab) -> APIRouter:
    api = APIRouter(prefix="/api/v1/evidence", tags=["Forensics"])

    @api.get("")
    def listings(
        offset: int = Query(0, ge=0, le=100000), incident: str | None = Query(None, max_length=36)
    ) -> list[Card]:
        stmt = select(Collection)
        if incident:
            stmt = stmt.where(Collection.incident == incident)
        with Session(lab.engine) as db:
            return [
                Card.model_validate(c, from_attributes=True)
                for c in db.scalars(
                    stmt.order_by(Collection.created.desc()).limit(20).offset(offset)
                )
            ]

    @api.post("")
    def collect(target: Scope) -> Card:
        with lab.writer() as db:
            return Card.model_validate(capture(db, target), from_attributes=True)

    @api.post("/{key}/view")
    def open_case(key: str) -> Detail:
        with lab.writer() as db:
            c = get(db, key)
            record(db, c, "VIEWED")
            return detail(db, c)

    @api.post("/{key}/verify")
    def check(key: str, item: str | None = Query(None, max_length=36)) -> Check:
        with lab.writer() as db:
            c = get(db, key)
            result = integrity(db, c, item)
            if not item:
                c.integrity = result
            record(
                db, c, "VERIFIED" if result == "VERIFIED" else "VERIFICATION_FAILED", result, item
            )
            return Check(status=result, item=item)

    @api.get("/{key}/custody")
    def custody(key: str, offset: int = Query(0, ge=0, le=100000)) -> list[Action]:
        with Session(lab.engine) as db:
            return history(db, get(db, key).id, offset)

    @api.post("/{key}/notes")
    def note(key: str, p: Text) -> dict[str, str]:
        with lab.writer() as db:
            record(db, get(db, key), "NOTE_ADDED", note=p.note)
        return {"status": "RECORDED"}

    @api.get("/{key}/export/{fmt}")
    def export(key: str, fmt: Literal["pdf", "json", "csv", "zip"]) -> Response:
        with lab.writer() as db:
            c = get(db, key)
            if c.integrity != "UNVERIFIED":
                c.integrity = integrity(db, c)
            d = detail(db, c)
            record(db, c, "EXPORTED", ref=fmt)
            if fmt == "zip":
                record(db, c, "PACKAGE_GENERATED")
            actions = history(db, key, limit=200)
        if fmt == "pdf":
            return download(render(d), "forensics.pdf", "application/pdf")
        if fmt == "csv":
            return download(timeline(d.items), "timeline.csv", "text/csv")
        if fmt == "json":
            return download(
                canonical(dict(manifest=d.manifest, checksum=d.checksum)),
                "manifest.json",
                "application/json",
            )
        return download(archive(d, actions), "case.zip", "application/zip")

    return api
