from typing import Any

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.schema_v2 import identifier, now
from app.soc_store import Incident


class Base(DeclarativeBase):
    pass


class Model(Base):
    __tablename__ = "forest_models"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    status: Mapped[str] = mapped_column(index=True)
    active: Mapped[bool] = mapped_column(default=False, index=True)
    info: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    checksum: Mapped[str | None]
    artifact: Mapped[str | None] = mapped_column(deferred=True)


class Evaluation(Base):
    __tablename__ = "forest_evaluations"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    model: Mapped[str] = mapped_column(ForeignKey(Model.id), index=True)
    report: Mapped[dict[str, Any]] = mapped_column(JSON)


class Detection(Base):
    __tablename__ = "detection_results"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    created: Mapped[str] = mapped_column(default=now, index=True)
    correlation: Mapped[str] = mapped_column(index=True)
    mode: Mapped[str]
    model: Mapped[str | None] = mapped_column(ForeignKey(Model.id))
    incident: Mapped[str | None] = mapped_column(ForeignKey(Incident.id))
    evidence: Mapped[list[int]] = mapped_column(JSON)
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
