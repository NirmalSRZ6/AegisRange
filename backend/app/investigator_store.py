from typing import Any

from sqlalchemy import JSON, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.evidence_store import Collection
from app.schema_v2 import identifier, now


class Base(DeclarativeBase):
    pass


class Message(Base):
    __tablename__ = "investigation_messages"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    collection: Mapped[str] = mapped_column(ForeignKey(Collection.id))
    created: Mapped[str] = mapped_column(default=now)
    ended: Mapped[str | None]
    status: Mapped[str] = mapped_column(index=True)
    model: Mapped[str]
    model_version: Mapped[str | None]
    question: Mapped[str]
    answer: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    error: Mapped[str | None]
    duration_ms: Mapped[float | None]
    __table_args__ = (Index("investigation_time", "collection", "created"),)
