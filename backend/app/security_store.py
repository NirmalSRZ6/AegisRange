"""Revision 0004. One invocation can have several previews and transition events."""

from sqlalchemy import ForeignKey, Index, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.agent_store import Run, Step
from app.schema_v2 import identifier, now


class Base(DeclarativeBase):
    pass


class Decision(Base):
    __tablename__ = "security_decisions"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    run_id: Mapped[str] = mapped_column(ForeignKey(Run.id), index=True)
    step_id: Mapped[str] = mapped_column(ForeignKey(Step.id), index=True)
    created_at: Mapped[str] = mapped_column(default=now, index=True)
    tool: Mapped[str]
    classification: Mapped[str]
    profile: Mapped[str]
    source: Mapped[str]
    scenario: Mapped[str | None]
    policy_version: Mapped[int | None]
    original: Mapped[str | None]
    decision: Mapped[str] = mapped_column(default="PENDING", index=True)
    reason: Mapped[str] = mapped_column(default="Awaiting evaluation")
    duration_ms: Mapped[float | None]
    outcome: Mapped[str] = mapped_column(default="PENDING")
    __table_args__ = (Index("decision_tool_time", "tool", "created_at"),)


class Audit(Base):
    __tablename__ = "security_audit"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    decision_id: Mapped[str] = mapped_column(ForeignKey(Decision.id), index=True)
    created_at: Mapped[str] = mapped_column(default=now, index=True)
    event: Mapped[str]


def mark(db: Session, d: Decision, event: str, outcome: str | None = None) -> None:
    if outcome:
        d.outcome = outcome
    db.flush()
    db.add(Audit(decision_id=d.id, event=event))


def close_open(db: Session, run: Run, state: str) -> None:
    for d in db.scalars(
        select(Decision).where(
            Decision.run_id == run.id, Decision.outcome.in_(("PENDING", "WAITING"))
        )
    ):
        result = "EXPIRED" if state == "TIMED_OUT" and d.outcome == "WAITING" else state
        if d.decision == "PENDING":
            d.decision = "ERROR"
            d.reason = "Evaluation interrupted"
        mark(db, d, result, result)
