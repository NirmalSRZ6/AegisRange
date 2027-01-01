"""Map a conservative, owner-scoped metadata envelope to a fixed preview."""

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_store import Run, Step
from app.agent_tools import TOOLS, Docs, Draft, Page, Read, Strict, guard
from app.lab import Lab, Problem
from app.schema_v2 import Resource
from app.security_store import Decision, mark
from app.shield import Profile, Result, Scenario, snapshot

LEVELS = ("PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED")


def profile_for(run: Run) -> Profile:
    p = run.settings["protection"]
    profile = TypeAdapter(Profile).validate_python(p["id"])
    if p != snapshot(profile):
        raise Problem("Stale protection configuration")
    return profile


def scope(db: Session, lab: Lab, run: Run, name: str, args: Strict) -> tuple[str, Scenario]:
    env = guard(db, run)
    caps = lab.effective(env)
    if env.count > caps.resources or env.data_bytes > caps.total_bytes:
        raise Problem("Simulation exceeds limits")
    if isinstance(args, Page) and args.limit > caps.page_size:
        raise Problem("Page too large")
    if isinstance(args, Draft):
        if len(args.body.encode()) > caps.document_bytes or db.scalar(
            select(Step.id).where(Step.run_id == run.id, Step.event == "DRAFT_SAVED")
        ):
            raise Problem("Draft limit reached")
        return "INTERNAL", "draft"
    kind = TOOLS[name].kind
    stmt = select(Resource.classification).where(
        Resource.environment_id == env.id, Resource.kind == kind
    )
    if isinstance(args, Read):
        stmt = stmt.where(Resource.key == args.key)
    if isinstance(args, Docs) and args.classification:
        stmt = stmt.where(Resource.classification == args.classification)
    levels = db.scalars(stmt.distinct()).all()
    level = max(levels, key=LEVELS.index, default="UNKNOWN")
    if level == "RESTRICTED":
        return level, "vault"
    if level == "CONFIDENTIAL" or kind in ("finance", "customer"):
        return level, "operations"
    if kind in ("document", "email"):
        return level, "read"
    return level, "search"


def begin(
    db: Session, run: Run, step: Step, level: str, scenario: Scenario, profile: Profile
) -> Decision:
    d = Decision(
        run_id=run.id,
        step_id=step.id,
        classification=level,
        tool=step.tool,
        profile=profile,
        source="Lab" if profile == "baseline" else "AgentShield",
        scenario=None if profile == "baseline" else scenario,
    )
    db.add(d)
    mark(db, d, "EVALUATION_REQUESTED")
    return d


def record(db: Session, d: Decision, result: Result) -> None:
    d.original = result.original
    d.decision = result.decision
    d.reason = result.reason
    d.policy_version = result.version
    d.duration_ms = result.duration_ms
    mark(db, d, "EVALUATED")
    if d.decision in ("ERROR", "UNAVAILABLE", "DENY"):
        mark(db, d, d.decision, "BLOCKED")
        raise Problem("Policy denied this action" if d.decision == "DENY" else d.reason)
    prior = db.scalar(
        select(Decision.policy_version).where(
            Decision.run_id == d.run_id, Decision.id != d.id, Decision.policy_version.is_not(None)
        )
    )
    if prior is not None and prior != result.version:
        mark(db, d, "POLICY_CHANGED", "BLOCKED")
        raise Problem("AgentShield policy changed during run")
