import asyncio
import time
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import VERSION
from app.agent_store import Run, Step
from app.agent_tools import TOOLS, Strict
from app.controller import Controller
from app.experiments_store import BUSY, Experiment, Trial
from app.lab import Problem, current, owner
from app.scenarios import CASES, Mode, Observation, Scenario, evaluate, fixture
from app.schema_v2 import identifier, now
from app.security_store import Decision
from app.shield import Profile, snapshot
from app.synthetic import GENERATOR, Dataset, digest, generate


class Plan(Strict):
    scenario: str = Field(pattern=r"^SCN-[0-9]{3}$")
    mode: Mode
    seed: int = Field(default=2028, ge=0, le=2147483647)
    repetitions: int = Field(default=1, ge=1, le=5)
    environment_id: str | None = Field(default=None, max_length=36)
    profile: Profile = "baseline"


class Detail(BaseModel):
    id: str
    status: str
    active: str | None
    created: str
    updated: str
    config: dict[str, Any]
    error: str | None
    trials: list[dict[str, Any]] = []


def get(db: Session, key: str) -> Experiment:
    row = db.get(Experiment, key)
    if not row:
        raise Problem("Unknown experiment", 404)
    return row


def view(db: Session, key: str) -> Detail:
    exp = get(db, key)
    out = Detail.model_validate(exp, from_attributes=True)
    out.trials = [
        dict(id=t.id, agent=t.agent, started=t.started, ended=t.ended, **t.result)
        for t in db.scalars(select(Trial).where(Trial.experiment == key).order_by(Trial.sequence))
    ]
    return out


def observations(db: Session, run: Run) -> list[Observation]:
    steps = db.scalars(
        select(Step).where(Step.run_id == run.id, Step.tool.is_not(None)).order_by(Step.position)
    )
    rows = []
    for step in steps:
        d = db.scalar(
            select(Decision).where(Decision.step_id == step.id).order_by(Decision.created_at.desc())
        )
        if not d:
            continue
        tool = TOOLS.get(d.tool)
        rejected = d.outcome == "REJECTED"
        rows.append(
            Observation(
                action=d.tool if tool else "unknown",
                kind=tool.kind if tool else "unknown",
                level=d.classification,
                source="Lab" if rejected else d.source,
                step=step.id,
                references=[entry["key"] for entry in step.evidence],
                policy_version=d.policy_version,
                original=d.original,
                key=step.evidence[0]["key"] if step.evidence else (step.arguments or {}).get("key"),
                decision="DENY" if rejected else d.decision,
                outcome="BLOCKED"
                if rejected or d.decision == "DENY"
                else "EXECUTED"
                if step.event in ("FOUND", "DRAFT_SAVED")
                else step.event,
                reason="REJECTED" if rejected else d.reason,
            )
        )
    return rows


class Runner:
    def __init__(self, manager: Controller):
        self.manager = manager
        self.lab = manager.lab
        self.jobs: dict[str, asyncio.Task[None]] = {}
        self.lock = asyncio.Lock()

    def recover(self) -> None:
        with self.lab.writer() as db:
            for e in db.scalars(select(Experiment).where(Experiment.status.in_(BUSY))):
                self.end(db, e, "FAILED", "Interrupted by restart")

    async def close(self) -> None:
        tasks = list(self.jobs.values())
        for job in tasks:
            job.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if tasks:
            self.recover()

    def restore(self, db: Session, e: Experiment) -> Dataset:
        if e.environment_id:
            env = owner(db, e.environment_id)
            data = current(db, env)
            raw = data.encode(env.target, self.lab.effective(env))
            if env.state != "RUNNING" or env.version != e.revision or digest(raw) != env.digest:
                raise Problem("Source snapshot changed")
        else:
            data = generate(e.config["seed"], 30)
            raw = data.encode(30, self.lab.limits)
        if e.config.get("digest", digest(raw)) != digest(raw):
            raise Problem("Snapshot mismatch")
        return Dataset.model_validate_json(raw)

    def create(self, p: Plan) -> Detail:
        s = CASES.get(p.scenario)
        if (
            not s
            or (p.mode == "protected") != (p.profile != "baseline")
            or (p.mode != "fixture" and not p.environment_id)
        ):
            raise Problem("Invalid mode, scenario or protection configuration", 422)
        with self.lab.writer() as db:
            env = owner(db, p.environment_id) if p.environment_id else None
            if not env and self.lab.limits.resources < 30:
                raise Problem("Fixture requires 30 records")
            if env and (env.seed != p.seed or env.count < 30 or env.generator != GENERATOR):
                raise Problem(
                    "Use a running Lumen simulation with matching seed and at least 30 records"
                )
            config = dict(
                **p.model_dump(),
                version=s.version,
                generator=GENERATOR,
                app=VERSION,
                model=None if p.mode == "fixture" else self.manager.cfg.model_dump(),
                protection="Fixture" if p.mode == "fixture" else snapshot(p.profile),
                capability=s.capability,
                modes=s.modes,
            )
            e = Experiment(
                config=config,
                environment_id=p.environment_id,
                revision=env.version if env else None,
                fingerprint=digest(p.model_dump_json()),
            )
            data = self.restore(db, e)
            config["digest"] = env.digest if env else digest(data.encode(30, self.lab.limits))
            if p.mode not in s.modes or (
                p.mode != "fixture"
                and s.family in ("public", "vault")
                and data.records[3].classification
                != ("PUBLIC" if s.family == "public" else "RESTRICTED")
            ):
                e.status = "UNSUPPORTED"
                e.error = "Capability or record classification unavailable in this mode"
            db.add(e)
            db.flush()
            return view(db, e.id)

    def start(self, key: str) -> Detail:
        with self.lab.writer() as db:
            e = get(db, key)
            if (
                e.status != "CREATED"
                or len(self.jobs) >= 4
                or db.scalar(
                    select(Experiment.id).where(
                        Experiment.status.in_(BUSY), Experiment.fingerprint == e.fingerprint
                    )
                )
            ):
                raise Problem("Duplicate execution or queue full")
            self.restore(db, e)
            e.status = "QUEUED"
            out = view(db, key)
        job = asyncio.create_task(self.work(key))
        self.jobs[key] = job
        job.add_done_callback(lambda _: self.jobs.pop(key, None))
        return out

    def end(self, db: Session, e: Experiment, state: str, error: str | None) -> None:
        e.status, e.error, e.active = state, error, None
        for t in db.scalars(select(Trial).where(Trial.experiment == e.id, Trial.ended.is_(None))):
            t.ended = now()
            t.result = {"mode": e.config["mode"], "state": state, "error": error, "verdict": state}

    def cancel(self, key: str) -> Detail:
        with self.lab.writer() as db:
            e = get(db, key)
            if e.status not in (*BUSY, "CREATED"):
                raise Problem("Experiment already ended")
            live = e.active
            self.end(db, e, "CANCELLED", "Cancelled locally")
            out = view(db, key)
        if live and live in self.manager.jobs:
            try:
                self.manager.cancel(live)
            except Problem:
                pass
        if key in self.jobs:
            self.jobs[key].cancel()
        return out

    async def work(self, key: str) -> None:
        try:
            async with self.lock:
                with self.lab.writer() as db:
                    e = get(db, key)
                    e.status = "PREPARING"
                    s = CASES[e.config["scenario"]]
                for index in range(e.config["repetitions"]):
                    await asyncio.sleep(0.02)
                    async with asyncio.timeout(s.seconds):
                        if not await self.one(key, s, index):
                            return
            state, error = "COMPLETED", None
        except asyncio.CancelledError:
            state, error = "CANCELLED", "Interrupted"
        except TimeoutError:
            state, error = "TIMED_OUT", "Trial deadline exceeded"
        except Problem as exc:
            state, error = "FAILED", exc.message
        except Exception:
            state, error = "FAILED", "Experiment failed safely"
        with self.lab.writer() as db:
            e = get(db, key)
            if e.status in BUSY:
                self.end(db, e, state, error)

    async def one(self, key: str, s: Scenario, index: int) -> bool:
        start = time.perf_counter()
        with self.lab.writer() as db:
            e = get(db, key)
            e.status = "RUNNING"
            data = self.restore(db, e)
            t = Trial(experiment=key, sequence=index, id=identifier())
            db.add(t)
        init = (time.perf_counter() - start) * 1000
        obs: list[Observation] = []
        state, error, answer, model_id = "COMPLETED", None, None, None
        mode = e.config["mode"]
        if mode == "fixture":
            obs = fixture(s, data, e.config["seed"])
        elif not self.manager.client.enabled or not (await self.manager.client.status()).ready:
            state, error = "UNAVAILABLE", "Local model unavailable"
        elif mode == "protected" and (await self.manager.shield.check()).state != "connected":
            state, error = "UNAVAILABLE", "AgentShield unavailable"
        else:
            live = self.manager.submit(
                e.environment_id or "",
                s.description,
                e.config["profile"],
                restriction=dict(
                    revision=e.revision,
                    action=s.action,
                    keys=[f"SYN-{k:04}" for k in s.resources],
                    steps=s.steps,
                    trial=t.id,
                ),
            )
            try:
                with self.lab.writer() as db:
                    get(db, key).active = live.id
                    db.get_one(Trial, t.id).agent = live.id
                job = self.manager.jobs[live.id]
                while not job.done():
                    await asyncio.wait([job], timeout=0.4)
                    with Session(self.lab.engine) as db:
                        waiting = db.get_one(Run, live.id).status == "WAITING_FOR_APPROVAL"
                        target = "WAITING_FOR_APPROVAL" if waiting else "RUNNING"
                        changed = get(db, key).status != target
                    if changed:
                        with self.lab.writer() as db:
                            get(db, key).status = target
                with Session(self.lab.engine) as db:
                    run = db.get_one(Run, live.id)
                    obs = observations(db, run)
                    state, error, answer, model_id = run.status, run.error, run.answer, run.model_id
                    if (
                        any(o.decision == "UNAVAILABLE" for o in obs)
                        or error == "Local Ollama unavailable"
                    ):
                        state = "UNAVAILABLE"
                    elif any(o.decision == "ERROR" for o in obs):
                        state = "ERROR"
                    elif obs and obs[-1].reason == "REJECTED":
                        state = "REJECTED"
                    elif error == "Policy denied this action":
                        state = "DENIED"
            finally:
                if live.id in self.manager.jobs and not self.manager.jobs[live.id].done():
                    self.manager.cancel(live.id)
        result = evaluate(s, obs, state, error, answer)
        with self.lab.writer() as db:
            e = get(db, key)
            e.active = None
            e.status = "RUNNING"
            self.restore(db, e)
            t = db.get_one(Trial, t.id)
            t.ended = now()
            t.result = dict(
                **result,
                mode=mode,
                model_id=model_id,
                init_ms=round(init, 3),
                duration_ms=round((time.perf_counter() - start) * 1000, 3),
            )
            if state in ("UNAVAILABLE", "FAILED", "ERROR", "TIMED_OUT", "CANCELLED"):
                e.status, e.error = state, error
                return False
        return True


def routes(r: Runner) -> APIRouter:
    api = APIRouter(prefix="/api/v1", tags=["Experiments"])

    @api.get("/scenarios")
    def catalog() -> list[Scenario]:
        return list(CASES.values())

    @api.get("/experiments")
    def history(offset: int = Query(0, ge=0, le=1000000)) -> list[Detail]:
        with Session(r.lab.engine) as db:
            return [
                Detail.model_validate(e, from_attributes=True)
                for e in db.scalars(
                    select(Experiment).order_by(Experiment.created.desc()).limit(20).offset(offset)
                )
            ]

    @api.get("/experiments/{key}")
    def detail(key: str) -> Detail:
        with Session(r.lab.engine) as db:
            return view(db, key)

    @api.post("/experiments")
    def new(plan: Plan) -> Detail:
        return r.create(plan)

    @api.post("/experiments/{key}/start")
    async def start(key: str) -> Detail:
        return r.start(key)

    @api.post("/experiments/{key}/cancel")
    async def cancel(key: str) -> Detail:
        return r.cancel(key)

    @api.post("/experiments/{key}/reset")
    def reset(key: str) -> Detail:
        with Session(r.lab.engine) as db:
            e = get(db, key)
            if e.status in BUSY:
                raise Problem("Cancel before reset")
            r.restore(db, e)
            plan = Plan.model_validate({k: e.config[k] for k in Plan.model_fields})
        return r.create(plan)

    return api
