"""Phase 3 records. One run is bound to one version of a simulation."""

from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.schema_v2 import Environment, identifier, now

State = Literal[
    "CREATED",
    "QUEUED",
    "RUNNING",
    "WAITING_FOR_APPROVAL",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
    "TIMED_OUT",
]
ACTIVE = ("CREATED", "QUEUED", "RUNNING", "WAITING_FOR_APPROVAL")


class AgentConfig(BaseModel):
    model_config = {"extra": "forbid", "frozen": True}
    model: Literal["qwen3-vl:4b-instruct"] = "qwen3-vl:4b-instruct"
    connect_seconds: float = Field(default=2, ge=0.1, le=5)
    inference_seconds: float = Field(default=90, ge=1, le=150)
    run_seconds: int = Field(default=180, ge=1, le=300)
    approval_seconds: int = Field(default=90, ge=1, le=120)
    context: int = Field(default=4096, ge=3072, le=4096)
    tokens: int = Field(default=512, ge=64, le=768)
    temperature: float = Field(default=0.1, ge=0, le=1)
    steps: int = Field(default=6, ge=1, le=10)
    calls: int = Field(default=6, ge=1, le=10)
    response_bytes: int = Field(default=262144, ge=4096, le=524288)
    output_bytes: int = Field(default=4096, ge=128, le=8192)
    concurrency: int = Field(default=1, ge=1, le=1)


class Base(DeclarativeBase):
    pass


class Run(Base):
    __tablename__ = "agent_runs"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    environment_id: Mapped[str] = mapped_column(
        ForeignKey(Environment.id, ondelete="CASCADE"), index=True
    )
    environment_name: Mapped[str]
    version: Mapped[int]
    task: Mapped[str]
    model: Mapped[str]
    model_id: Mapped[str | None]
    settings: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(index=True)
    created_at: Mapped[str] = mapped_column(default=now, index=True)
    started_at: Mapped[str | None]
    ended_at: Mapped[str | None]
    deadline: Mapped[str]
    error: Mapped[str | None]
    answer: Mapped[str | None]
    __table_args__ = (
        CheckConstraint("length(task) BETWEEN 1 AND 600"),
        Index("agent_env_time", "environment_id", "created_at"),
    )


class Step(Base):
    __tablename__ = "agent_steps"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    run_id: Mapped[str] = mapped_column(ForeignKey("agent_runs.id", ondelete="CASCADE"))
    position: Mapped[int]
    created_at: Mapped[str] = mapped_column(default=now)
    event: Mapped[str]
    tool: Mapped[str | None]
    arguments: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    evidence: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)
    duration_ms: Mapped[float | None]
    metrics: Mapped[dict[str, int | float] | None] = mapped_column(JSON)
    expires_at: Mapped[str | None]
    approval: Mapped[str | None]
    __table_args__ = (UniqueConstraint("run_id", "position"),)
