from typing import Any

from sqlalchemy import JSON, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.schema_v2 import identifier, now


class Base(DeclarativeBase):
    pass


class Event(Base):
    __tablename__ = "security_events"
    __table_args__ = (
        Index("event_group", "correlation", "occurred"),
        Index("event_kind", "category", "cursor"),
        {"sqlite_autoincrement": True},
    )
    cursor: Mapped[int] = mapped_column(primary_key=True)
    uid: Mapped[str] = mapped_column(unique=True)
    occurred: Mapped[str] = mapped_column(index=True)
    ingested: Mapped[str] = mapped_column(default=now)
    category: Mapped[str]
    source: Mapped[str] = mapped_column(index=True)
    action: Mapped[str]
    outcome: Mapped[str] = mapped_column(index=True)
    correlation: Mapped[str]
    simulation: Mapped[str | None] = mapped_column(index=True)
    experiment: Mapped[str | None] = mapped_column(index=True)
    agent: Mapped[str | None]
    step: Mapped[str | None]
    mode: Mapped[str]
    extra: Mapped[dict[str, Any]] = mapped_column(JSON)


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    correlation: Mapped[str] = mapped_column(index=True)
    title: Mapped[str]
    status: Mapped[str] = mapped_column(index=True, default="OPEN")
    created: Mapped[str] = mapped_column(default=now, index=True)
    mode: Mapped[str]
    experiment: Mapped[str | None]


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    correlation: Mapped[str] = mapped_column(index=True)
    incident: Mapped[str | None] = mapped_column(ForeignKey(Incident.id), index=True)
    title: Mapped[str]
    detector: Mapped[str]
    mode: Mapped[str]
    severity: Mapped[str]
    status: Mapped[str] = mapped_column(default="NEW", index=True)
    disposition: Mapped[str | None]
    evidence: Mapped[list[int]] = mapped_column(JSON)


class Note(Base):
    __tablename__ = "investigation_notes"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    alert: Mapped[str | None] = mapped_column(ForeignKey(Alert.id), index=True)
    incident: Mapped[str | None] = mapped_column(ForeignKey(Incident.id), index=True)
    status: Mapped[str]
    text: Mapped[str]
