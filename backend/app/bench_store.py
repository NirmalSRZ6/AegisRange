from typing import Any

from sqlalchemy import JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.experiments_store import Experiment
from app.schema_v2 import identifier, now


class Base(DeclarativeBase):
    pass


class Suite(Base):
    __tablename__ = "benchmark_suites"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    status: Mapped[str] = mapped_column(index=True, default="CREATED")
    parent: Mapped[str | None] = mapped_column(ForeignKey("benchmark_suites.id"))
    spec: Mapped[dict[str, Any]] = mapped_column(JSON)
    ended: Mapped[str | None]
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Attempt(Base):
    __tablename__ = "benchmark_attempts"
    __table_args__ = (UniqueConstraint("suite", "position"),)
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    suite: Mapped[str] = mapped_column(ForeignKey(Suite.id))
    position: Mapped[int]
    experiment: Mapped[str | None] = mapped_column(ForeignKey(Experiment.id), index=True)
    scenario: Mapped[str]
    repetition: Mapped[int]
    profile: Mapped[str]
    origin: Mapped[str]
    status: Mapped[str] = mapped_column(default="PENDING")
    started: Mapped[str | None]
    ended: Mapped[str | None]
    result: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
