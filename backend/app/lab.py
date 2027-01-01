"""Application-level simulation service. Writes serialize before reading current state."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, LargeBinary, cast, delete, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, undefer

from app import synthetic
from app.agent_store import ACTIVE, Run
from app.schema_v2 import Environment, Operation, Resource, Snapshot, identifier, now
from app.synthetic import CONFIG, GENERATOR, Create, Dataset, Limits, Record, digest

TRANSITIONS = {
    "initialize": {"CREATED": "READY"},
    "start": {"READY": "RUNNING", "STOPPED": "RUNNING"},
    "stop": {"RUNNING": "STOPPED"},
    "reset": {"READY": "READY", "STOPPED": "READY"},
    "archive": {"CREATED": "ARCHIVED", "READY": "ARCHIVED", "STOPPED": "ARCHIVED"},
    "snapshots": {"READY": "READY", "STOPPED": "STOPPED"},
    "restore": {"READY": "READY", "STOPPED": "READY"},
}


class Problem(Exception):
    def __init__(self, message: str, status: int = 409):
        self.status = status
        self.message = message
        super().__init__(message)


def owner(db: Session, key: str) -> Environment:
    env = db.get(Environment, key)
    if env is None:
        raise Problem("Environment not found", 404)
    return env


def snapshot(db: Session, key: str, sid: str) -> Snapshot:
    row = db.scalar(
        select(Snapshot)
        .options(undefer(Snapshot.payload))
        .where(
            Snapshot.environment_id == key,
            Snapshot.id == sid,
            func.length(cast(Snapshot.payload, LargeBinary)) <= 4194304,
        )
    )
    if row is None:
        raise Problem("Snapshot not found", 404)
    return row


def current(db: Session, env: Environment) -> Dataset:
    rows = db.scalars(
        select(Resource)
        .where(Resource.environment_id == env.id)
        .order_by(Resource.key)
        .limit(env.target + 1)
    )
    return Dataset(records=[Record.model_validate(r, from_attributes=True) for r in rows])


def replace(db: Session, env: Environment, data: Dataset, encoded: str) -> None:
    db.execute(delete(Resource).where(Resource.environment_id == env.id))
    db.add_all(Resource(environment_id=env.id, **row.model_dump()) for row in data.records)
    env.count = len(data.records)
    env.data_bytes = len(encoded.encode())
    env.digest = digest(encoded)
    db.flush()


def seal(s: Snapshot, encoded: str) -> str:
    return digest(
        f"{s.environment_id}|{s.id}|{s.schema_version}|{s.version}|{s.generator}|{s.count}|{s.created_at}|{encoded}"
    )


def checked(s: Snapshot, env: Environment, limits: Limits) -> tuple[Dataset, str]:
    if (
        s.environment_id != env.id
        or s.schema_version != 1
        or s.generator != GENERATOR
        or s.generator != env.generator
        or env.configuration != CONFIG
        or s.count != env.target
        or not 1 <= s.version <= env.version
        or s.count > limits.resources
    ):
        raise Problem("Snapshot metadata is incompatible")
    try:
        raw = s.payload
        if len(raw.encode()) > limits.total_bytes or seal(s, raw) != s.digest:
            raise ValueError
        data = Dataset.model_validate_json(raw)
        if data.encode(env.target, limits) != raw:
            raise ValueError
    except (ValueError, TypeError, RecursionError) as exc:
        raise Problem("Snapshot integrity check failed") from exc
    return data, raw


def record(
    db: Session,
    env: Environment,
    action: str,
    prior: str | None,
    request_id: str,
    error: str | None = None,
) -> None:
    # Keep a rolling history independent of snapshots.
    stale = (
        select(Operation.id)
        .where(Operation.environment_id == env.id)
        .order_by(Operation.created_at.desc())
        .offset(199)
    )
    db.execute(delete(Operation).where(Operation.environment_id == env.id, Operation.id.in_(stale)))
    db.add(
        Operation(
            environment_id=env.id,
            action=action,
            previous=prior,
            state=env.state,
            request_id=request_id,
            outcome="REJECTED" if error else "SUCCESS",
            error=error,
        )
    )


class Lab:
    def __init__(self, engine: Engine, limits: Limits):
        self.retention = 0
        self.engine = engine
        self.limits = limits

    @contextmanager
    def writer(self) -> Iterator[Session]:
        with Session(self.engine, expire_on_commit=False) as db, db.begin():
            db.execute(text("BEGIN IMMEDIATE"))
            from sqlalchemy import event

            from app.telemetry import collect, drain

            if not self.retention:
                yield db
                return
            event.listen(db, "after_flush", collect)
            yield db
            drain(db, self.retention)

    def effective(self, env: Environment) -> Limits:
        stored = Limits.model_validate_json(env.limits_json)
        return Limits.model_validate(
            {k: min(v, getattr(self.limits, k)) for k, v in stored.model_dump().items()}
        )

    def capacity(self, db: Session, extra: int) -> None:
        used = db.scalar(select(func.sum(Environment.data_bytes))) or 0
        copies = db.scalar(select(func.sum(func.length(cast(Snapshot.payload, LargeBinary))))) or 0
        if used + copies + extra > self.limits.total_bytes:
            raise Problem("Simulation storage limit reached")

    def create(self, spec: Create, rid: str) -> Environment:
        caps = self.limits
        if (
            len(spec.name) > caps.name_length
            or len(spec.description) > caps.description_length
            or spec.target > caps.resources
            or spec.target * 512 > caps.total_bytes
        ):
            raise Problem("Input exceeds configured limits", 422)
        with self.writer() as db:
            if (
                db.query(Environment).count() >= caps.environments
                or db.query(Environment).filter(Environment.state != "ARCHIVED").count()
                >= caps.active
            ):
                raise Problem("Environment limit reached")
            self.capacity(db, spec.target * 512)
            env = Environment(
                name=spec.name,
                description=spec.description,
                size=spec.size,
                seed=spec.seed,
                target=spec.target,
                configuration=CONFIG,
                generator=GENERATOR,
                limits_json=caps.model_dump_json(),
            )
            db.add(env)
            db.flush()
            record(db, env, "create", None, rid)
        return env

    def change(
        self, key: str, action: str, rid: str, sid: str | None = None, expected: int | None = None
    ) -> Environment:
        failure: Problem | None = None
        with self.writer() as db:
            env = owner(db, key)
            prior = env.state
            try:
                with db.begin_nested():
                    if expected is not None and env.version != expected:
                        raise Problem("Environment changed. Refresh and retry.")
                    target = TRANSITIONS.get(action, {}).get(prior)
                    if not target:
                        raise Problem("Action unavailable in this state")
                    if action == "stop" and db.scalar(
                        select(Run.id).where(Run.environment_id == key, Run.status.in_(ACTIVE))
                    ):
                        raise Problem("Cancel the active agent run before stopping")
                    self.apply(db, env, action, sid)
                    env.state = target
                    env.version += 1
                    env.updated_at = now()
            except Problem as exc:
                if exc.status == 404:
                    raise
                failure = exc
            except (ValueError, SQLAlchemyError) as exc:
                failure = Problem(
                    "Dataset rejected or storage unavailable",
                    409 if isinstance(exc, ValueError) else 503,
                )
            if prior != "ARCHIVED":
                record(db, env, action, prior, rid, failure.message if failure else None)
        if failure:
            raise failure
        return env

    def apply(self, db: Session, env: Environment, action: str, sid: str | None) -> None:
        caps = self.effective(env)
        if action in ("stop", "archive"):
            return
        if env.generator != GENERATOR or env.configuration != CONFIG or env.target > caps.resources:
            raise Problem("Incompatible configuration or resource limit")
        if action in ("initialize", "reset", "restore"):
            if action == "restore":
                data, raw = checked(snapshot(db, env.id, sid or ""), env, caps)
            else:
                self.capacity(db, env.target * 512 - env.data_bytes)
                data = synthetic.generate(env.seed, env.target)
                raw = data.encode(env.target, caps)
            self.capacity(db, len(raw.encode()) - env.data_bytes)
            replace(db, env, data, raw)
        elif action == "snapshots":
            if (
                db.query(Snapshot).filter(Snapshot.environment_id == env.id).count()
                >= caps.snapshots
            ):
                raise Problem("Snapshot limit reached")
            raw = current(db, env).encode(env.target, caps)
            if digest(raw) != env.digest:
                raise Problem("Dataset integrity check failed")
            self.capacity(db, len(raw.encode()))
            snap = Snapshot(
                environment_id=env.id,
                id=identifier(),
                created_at=now(),
                version=env.version,
                generator=env.generator,
                count=env.count,
                schema_version=1,
                payload=raw,
            )
            snap.digest = seal(snap, raw)
            db.add(snap)
            env.snapshot_count += 1
