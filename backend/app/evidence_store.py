from typing import Any

from sqlalchemy import JSON, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.experiments_store import Experiment
from app.schema_v2 import identifier, now
from app.soc_store import Incident


class Base(DeclarativeBase):
    pass


class Collection(Base):
    __tablename__ = "evidence_collections"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    incident: Mapped[str | None] = mapped_column(ForeignKey(Incident.id), index=True)
    experiment: Mapped[str | None] = mapped_column(ForeignKey(Experiment.id), index=True)
    created: Mapped[str] = mapped_column(default=now, index=True)
    mode: Mapped[str]
    manifest: Mapped[dict[str, Any]] = mapped_column(JSON)
    checksum: Mapped[str]
    integrity: Mapped[str] = mapped_column(default="UNVERIFIED")


class Item(Base):
    __tablename__ = "evidence_items"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    collection: Mapped[str] = mapped_column(ForeignKey(Collection.id))
    occurred: Mapped[str]
    kind: Mapped[str]
    body: Mapped[dict[str, Any]] = mapped_column(JSON)
    checksum: Mapped[str]
    __table_args__ = (Index("item_time", "collection", "occurred", "id"),)


class Custody(Base):
    __tablename__ = "custody_history"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    collection: Mapped[str] = mapped_column(ForeignKey(Collection.id))
    created: Mapped[str] = mapped_column(default=now)
    action: Mapped[str]
    result: Mapped[str]
    reference: Mapped[str | None]
    note: Mapped[str | None]
    __table_args__ = (Index("custody_time", "collection", "created"),)
