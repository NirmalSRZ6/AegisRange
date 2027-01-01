from typing import Any

from sqlalchemy import JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.agent_store import Run
from app.schema_v2 import Environment, identifier, now

BUSY = ("QUEUED", "PREPARING", "RUNNING", "WAITING_FOR_APPROVAL")


class Base(DeclarativeBase):
    pass


class Experiment(Base):
    __tablename__ = "experiments"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    updated: Mapped[str] = mapped_column(default=now, onupdate=now)
    environment_id: Mapped[str | None] = mapped_column(ForeignKey(Environment.id))
    revision: Mapped[int | None]
    config: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="CREATED", index=True)
    error: Mapped[str | None]
    active: Mapped[str | None] = mapped_column(ForeignKey(Run.id))
    fingerprint: Mapped[str] = mapped_column(index=True)


class Trial(Base):
    __tablename__ = "experiment_trials"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    experiment: Mapped[str] = mapped_column(ForeignKey(Experiment.id))
    agent: Mapped[str | None] = mapped_column(ForeignKey(Run.id), unique=True)
    sequence: Mapped[int]
    started: Mapped[str] = mapped_column(default=now)
    ended: Mapped[str | None]
    result: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    __table_args__ = (UniqueConstraint("experiment", "sequence"),)
