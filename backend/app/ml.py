"""Local training supervisor and advisory detections."""

import asyncio
import csv
import io
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from threading import Event as Stop
from threading import Thread
from typing import Any

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.agent_tools import Strict
from app.detection import RULES, Rule, indicators, window
from app.forest import decision, evaluate, restore
from app.lab import Lab, Problem
from app.ml_store import Detection, Evaluation, Model
from app.schema_v2 import identifier
from app.soc_store import Event
from app.synthetic import digest
from app.telemetry import Stored, finding, follow


@lru_cache(maxsize=1)
def verified(raw: str, checksum: str) -> dict[str, Any]:
    return dict(restore(raw, checksum)["behaviour"])


def detect(db: Session, e: Event) -> None:
    start = time.perf_counter()
    rows = list(
        db.scalars(
            select(Event)
            .where(
                Event.correlation == e.correlation,
                Event.cursor <= e.cursor,
                (Event.category == "operation") | (Event.cursor == e.cursor),
                Event.occurred <= e.occurred,
            )
            .order_by(Event.cursor.desc())
            .limit(64)
        )
    )
    signals = window(
        [
            Stored.model_validate(r, from_attributes=True)
            for r in reversed(rows)
            if r.category == "operation" or r.cursor == e.cursor
        ]
    )
    refs = [s.cursor for s in signals if isinstance(s, Stored)]
    hits = indicators(signals)
    model = (
        db.scalar(select(Model).where(Model.active.is_(True)))
        if e.category == "operation"
        else None
    )
    try:
        data = decision(
            signals, hits, verified(model.artifact or "", model.checksum or "") if model else None
        )
    except (ValueError, TypeError, OverflowError, IndexError, KeyError, RecursionError):
        data = decision(signals, hits, None)
        data["error"] = "Model inference unavailable"
        finding(db, e, "model.health", "Model inference unavailable", "low", [e.cursor], False)
    data["latency_ms"] = (time.perf_counter() - start) * 1000
    result = Detection(
        id=identifier(),
        correlation=e.correlation,
        mode=e.mode,
        model=model.id if model else None,
        evidence=refs,
        result=data,
    )
    db.add(result)
    follow(
        db,
        e,
        "detection",
        "score",
        "MATCH"
        if data["combined"]
        else "HEALTH"
        if hits
        else "ABSTAIN"
        if data["combined"] is None
        else "CLEAR",
        result.id,
    )
    for hit in hits:
        evidence = [s.cursor for s in signals if isinstance(s, Stored) and s.uid in hit["evidence"]]
        alert = finding(
            db,
            e,
            hit["id"] + ".v1",
            hit["title"],
            hit["severity"],
            evidence,
            hit["group"] != "health",
        )
        if alert.incident:
            result.incident = alert.incident
    if data["anomaly"] and model:
        alert = finding(db, e, "IF." + model.id, "Unusual activity window", "medium", refs)
        result.incident = alert.incident


class Training(Strict):
    seed: int = Field(default=2028, ge=0, le=2147483647)
    trees: int = Field(default=48, ge=16, le=96, multiple_of=2)


class Info(BaseModel):
    id: str
    created: str
    status: str
    active: bool
    info: dict[str, Any]
    checksum: str | None


class Study(BaseModel):
    id: str
    model: str
    created: str
    report: dict[str, Any]


class Result(BaseModel):
    id: str
    created: str
    correlation: str
    mode: str
    model: str | None
    incident: str | None
    evidence: list[int]
    result: dict[str, Any]


FINAL = ("FAILED", "CANCELLED", "FROZEN")


def train(
    seed: int, trees: int, progress: Callable[[str], None], stop: Stop
) -> tuple[str, dict[str, Any]]:
    # Keep native library loading off the web server and restrict CPU fan-out.
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper()
        in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "LANG", "LOCALAPPDATA", "USERPROFILE")
    }
    env.update(
        OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", LOKY_MAX_CPU_COUNT="1"
    )
    with subprocess.Popen(
        [sys.executable, "-B", "-m", "app.fit_job", str(seed), str(trees)],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as child:
        done = Stop()

        def watch() -> None:
            deadline = time.monotonic() + 240
            while not done.wait(0.2):
                if stop.is_set() or time.monotonic() > deadline:
                    child.terminate()
                    return

        monitor = Thread(target=watch, daemon=True)
        monitor.start()
        try:
            if not child.stdout:
                raise ValueError("Worker unavailable")
            while line := child.stdout.readline(4500000):
                if line.startswith(b"["):
                    raw, info = json.loads(line)
                    if child.wait(timeout=10) != 0:
                        break
                    restore(raw, digest(raw))
                    return raw, info
                stage = line.decode("ascii").strip()
                if stage not in {"FITTING", "VALIDATING_POLICY", "VALIDATING_BEHAVIOUR"}:
                    break
                progress(stage)
            raise ValueError("Training failed")
        finally:
            done.set()
            if child.poll() is None:
                child.terminate()
            monitor.join(1)


class Supervisor:
    def __init__(self, lab: Lab):
        self.lab = lab
        self.job: asyncio.Task[None] | None = None
        self.stop = Stop()
        self.evaluating = False
        self.current = ""

    def recover(self) -> None:
        with self.lab.writer() as db:
            db.execute(update(Model).where(Model.status.not_in(FINAL)).values(status="FAILED"))

    async def close(self) -> None:
        self.stop.set()
        if self.job:
            await self.job

    def start(self, spec: Training) -> Info:
        if self.evaluating or (self.job and not self.job.done()):
            raise Problem("Training or evaluation in progress")
        with self.lab.writer() as db:
            row = Model(status="GENERATING", info=spec.model_dump())
            db.add(row)
            db.flush()
        self.current = row.id
        self.stop.clear()
        self.job = asyncio.create_task(asyncio.to_thread(self.fit, row.id, spec))
        return Info.model_validate(row, from_attributes=True)

    def fit(self, key: str, spec: Training) -> None:
        def progress(stage: str) -> None:
            if self.stop.is_set():
                raise InterruptedError
            with self.lab.writer() as db:
                db.get_one(Model, key).status = stage

        try:
            raw, info = train(spec.seed, spec.trees, progress, self.stop)
            progress("VERIFYING")
            with self.lab.writer() as db:
                if self.stop.is_set():
                    raise InterruptedError
                m = db.get_one(Model, key)
                m.info, m.artifact, m.checksum, m.status = info, raw, digest(raw), "FROZEN"
        except Exception:
            with self.lab.writer() as db:
                db.get_one(Model, key).status = "CANCELLED" if self.stop.is_set() else "FAILED"


def frozen(db: Session, key: str) -> Model:
    model = db.get(Model, key)
    if not model or model.status != "FROZEN":
        raise Problem("Frozen model required")
    try:
        restore(model.artifact or "", model.checksum or "")
    except (ValueError, KeyError, TypeError, IndexError, RecursionError, OverflowError) as exc:
        raise Problem("Model incompatible or damaged") from exc
    return model


def safe(value: Any) -> str:
    s = "N/A" if value is None else str(value)
    return (
        "'" + s
        if s.lstrip().startswith(("=", "+", "-", "@")) or s.startswith(("\t", "\r", "\n"))
        else s
    )


def routes(worker: Supervisor) -> APIRouter:
    api = APIRouter(prefix="/api/v1", tags=["Advisory detection"])
    lab = worker.lab

    @api.get("/detection/rules")
    def rules() -> list[Rule]:
        return RULES

    @api.get("/detection/results")
    def scores(
        offset: int = Query(0, ge=0, le=1000000), correlation: str = Query("", max_length=100)
    ) -> list[Result]:
        stmt = select(Detection)
        if correlation:
            stmt = stmt.where(Detection.correlation == correlation)
        with Session(lab.engine) as db:
            return [
                Result.model_validate(m, from_attributes=True)
                for m in db.scalars(
                    stmt.order_by(Detection.created.desc()).offset(offset).limit(20)
                )
            ]

    @api.get("/ml/models")
    def models(offset: int = Query(0, ge=0, le=1000000)) -> list[Info]:
        with Session(lab.engine) as db:
            return [
                Info.model_validate(m, from_attributes=True)
                for m in db.scalars(
                    select(Model).order_by(Model.created.desc()).limit(20).offset(offset)
                )
            ]

    @api.get("/ml/active")
    def active() -> Info | None:
        with Session(lab.engine) as db:
            model = db.scalar(select(Model).where(Model.active.is_(True)))
            return Info.model_validate(model, from_attributes=True) if model else None

    @api.post("/ml/training")
    async def start(spec: Training) -> Info:
        return worker.start(spec)

    @api.post("/ml/training/{key}/cancel")
    async def cancel(key: str) -> dict[str, str]:
        if worker.current != key or not worker.job or worker.job.done():
            raise Problem("No active training")
        worker.stop.set()
        return {"status": "Cancellation requested"}

    @api.post("/ml/models/{key}/activate")
    def activate(key: str) -> Info:
        with lab.writer() as db:
            model = frozen(db, key)
            if not db.scalar(select(Evaluation.id).where(Evaluation.model == key)):
                raise Problem("Evaluate before activation")
            db.execute(update(Model).where(Model.active.is_(True)).values(active=False))
            model.active = True
            return Info.model_validate(model, from_attributes=True)

    @api.post("/ml/models/{key}/evaluate")
    async def test(key: str) -> Study:
        if worker.evaluating or (worker.job and not worker.job.done()):
            raise Problem("Training or evaluation in progress")
        with Session(lab.engine) as db:
            model = frozen(db, key)
        worker.evaluating = True
        try:
            report = await asyncio.to_thread(
                evaluate, model.artifact or "", model.checksum or "", model.info
            )
            with lab.writer() as db:
                row = Evaluation(model=key, report=report)
                db.add(row)
                db.flush()
                return Study.model_validate(row, from_attributes=True)
        finally:
            worker.evaluating = False

    @api.get("/ml/evaluations")
    def evaluations(offset: int = Query(0, ge=0, le=1000000)) -> list[Study]:
        with Session(lab.engine) as db:
            return [
                Study.model_validate(r, from_attributes=True)
                for r in db.scalars(
                    select(Evaluation).order_by(Evaluation.created.desc()).limit(20).offset(offset)
                )
            ]

    @api.get("/ml/evaluations/{key}/csv")
    def export(key: str) -> Response:
        with Session(lab.engine) as db:
            study = db.get(Evaluation, key)
            if not study:
                raise Problem("No evaluation", 404)
            buf = io.StringIO()
            writer = csv.writer(buf)
            fields = [
                "n",
                "tp",
                "tn",
                "fp",
                "fn",
                "precision",
                "recall",
                "f1",
                "fpr",
                "fnr",
                "balanced",
                "ms",
            ]
            writer.writerow(["model", "origin", "method", *fields])
            for name, stats in study.report["results"].items():
                writer.writerow(
                    [
                        safe(study.model),
                        safe(study.report["origin"]),
                        safe(name),
                        *[safe(stats[k]) for k in fields],
                    ]
                )
            return Response(
                buf.getvalue(),
                media_type="text/csv",
                headers={"Content-Disposition": "attachment; filename=evaluation.csv"},
            )

    return api
