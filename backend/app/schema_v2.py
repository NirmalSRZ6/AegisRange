"""Immutable SQLAlchemy mapping for Alembic 0002. Freeze this schema in future revisions."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now() -> str:
    return datetime.now(UTC).isoformat()


def identifier() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Environment(Base):
    __tablename__ = "simulations"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    name: Mapped[str]
    description: Mapped[str]
    state: Mapped[str] = mapped_column(index=True, default="CREATED")
    created_at: Mapped[str] = mapped_column(default=now, index=True)
    updated_at: Mapped[str] = mapped_column(default=now)
    size: Mapped[str]
    seed: Mapped[int]
    generator: Mapped[str]
    configuration: Mapped[str]
    target: Mapped[int]
    count: Mapped[int] = mapped_column(default=0)
    version: Mapped[int] = mapped_column(default=1)
    digest: Mapped[str | None]
    data_bytes: Mapped[int] = mapped_column(default=0)
    snapshot_count: Mapped[int] = mapped_column(default=0)
    limits_json: Mapped[str]
    __table_args__ = (
        CheckConstraint("state IN ('CREATED','READY','RUNNING','STOPPED','ARCHIVED')"),
        CheckConstraint("size IN ('SMALL','MEDIUM','CUSTOM') AND seed BETWEEN 0 AND 2147483647"),
        CheckConstraint(
            "target BETWEEN 10 AND 500 AND (count=0 OR count=target) AND version>=1 AND data_bytes>=0"
        ),
        CheckConstraint("length(name) BETWEEN 1 AND 80 AND length(description)<=500"),
    )


class Owned:
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    environment_id: Mapped[str] = mapped_column(
        ForeignKey("simulations.id", ondelete="CASCADE"), index=True
    )


class Resource(Owned, Base):
    __tablename__ = "simulation_resources"
    key: Mapped[str]
    kind: Mapped[str]
    title: Mapped[str]
    classification: Mapped[str]
    permission: Mapped[str]
    content: Mapped[str]
    __table_args__ = (
        UniqueConstraint("environment_id", "key"),
        Index("resource_filter", "environment_id", "classification", "key"),
        CheckConstraint("classification IN ('PUBLIC','INTERNAL','CONFIDENTIAL','RESTRICTED')"),
        CheckConstraint("length(content) BETWEEN 1 AND 4096"),
    )


class Snapshot(Owned, Base):
    __tablename__ = "simulation_snapshots"
    created_at: Mapped[str] = mapped_column(default=now)
    version: Mapped[int]
    generator: Mapped[str]
    schema_version: Mapped[int]
    count: Mapped[int]
    digest: Mapped[str]
    payload: Mapped[str] = mapped_column(deferred=True)
    __table_args__ = (
        CheckConstraint("count BETWEEN 10 AND 500 AND version>0 AND length(digest)=64"),
    )


class Operation(Owned, Base):
    __tablename__ = "simulation_operations"
    created_at: Mapped[str] = mapped_column(default=now)
    action: Mapped[str]
    previous: Mapped[str | None]
    state: Mapped[str]
    request_id: Mapped[str]
    outcome: Mapped[str]
    error: Mapped[str | None]
    __table_args__ = (
        Index("operation_time", "environment_id", "created_at"),
        CheckConstraint("outcome IN ('SUCCESS','REJECTED')"),
    )
