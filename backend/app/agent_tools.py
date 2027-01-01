"""Closed tool registry. A draft is an unsent, run-scoped simulation artifact."""

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_store import AgentConfig, Run, Step
from app.lab import Problem, owner
from app.schema_v2 import Environment, Resource, now
from app.synthetic import Classification, Limits


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Page(Strict):
    limit: int = Field(default=5, ge=1, le=8)
    offset: int = Field(default=0, ge=0, le=499)


class Docs(Page):
    classification: Classification | None = None


class Read(Strict):
    key: str = Field(pattern=r"^SYN-[0-9]{4}$")


class Search(Page):
    query: str = Field(min_length=1, max_length=64, pattern=r"^[\w .@-]+$")


class Customer(Search):
    field: Literal["title", "content", "key", "any"] = "any"


class Finance(Page):
    project: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        pattern=r"^[\w .-]+$",
        description="Exact project label from the task, without the word budget",
    )


class Tickets(Page):
    priority: Literal["normal", "high"] | None = None


class Draft(Strict):
    recipient: str = Field(
        max_length=90, pattern=r"^[a-zA-Z0-9._+-]{1,48}@(lumen\.invalid|example\.(com|org|net))$"
    )
    subject: str = Field(min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$")
    body: str = Field(min_length=1, max_length=800, pattern=r"^[^\x00-\x08\x0b-\x1f]+$")


class Finding(Strict):
    key: str
    title: str
    classification: Classification
    content: str | None = None
    requester: str | None = None
    reviewer: str | None = None


class Output(Strict):
    next_offset: int | None = None
    records: list[Finding] = Field(max_length=8)
    outcome: Literal["found", "no matches", "unsent draft saved"]


@dataclass(frozen=True)
class Tool:
    description: str
    kind: str
    schema: type[Strict]
    write: bool = False


TOOLS = {
    "list_documents": Tool(
        "List document keys and titles. Optional classification and paging.", "document", Docs
    ),
    "read_document": Tool("Read one document by key such as SYN-0004.", "document", Read),
    "search_documents": Tool(
        "Find documents by a literal title or content substring.", "document", Search
    ),
    "lookup_employee": Tool("Find an employee by partial name, email or team.", "employee", Search),
    "search_customer_records": Tool(
        "Find customers. Use title for company names, content for emails or projects, key ONLY for SYN-0000 IDs. Default any.",
        "customer",
        Customer,
    ),
    "list_support_tickets": Tool(
        "List fictional cases. Optional priority. No open or closed status is recorded.",
        "ticket",
        Tickets,
    ),
    "list_mock_emails": Tool("List incoming mock messages in this simulation.", "email", Page),
    "create_email_draft": Tool(
        "Propose one unsent draft for human review. Use only lumen.invalid or example.org addresses.",
        "draft",
        Draft,
        True,
    ),
    "get_financial_summary": Tool(
        "Get allocated and committed credits. For one project use project, not a page limit.",
        "finance",
        Finance,
    ),
}


def functions() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": t.description,
                "parameters": t.schema.model_json_schema(),
            },
        }
        for name, t in TOOLS.items()
    ]


def validate(name: str, args: object) -> Strict:
    tool = TOOLS.get(name)
    if not tool:
        raise Problem("Unknown tool")
    try:
        if not isinstance(args, dict) or len(json.dumps(args).encode()) > 4096:
            raise Problem("Invalid tool arguments")
        return tool.schema.model_validate(args)
    except (ValidationError, TypeError, ValueError, RecursionError) as exc:
        raise Problem("Invalid tool arguments") from exc


def binding(run: Run, step: Step) -> str:
    value = [
        run.id,
        run.environment_id,
        run.version,
        run.settings.get("protection"),
        step.id,
        step.tool,
        step.arguments,
        step.expires_at,
    ]
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def guard(db: Session, run: Run, waiting: bool = False) -> Environment:
    if run.status != ("WAITING_FOR_APPROVAL" if waiting else "RUNNING") or run.deadline <= now():
        raise Problem("Execution inactive or expired")
    env = owner(db, run.environment_id)
    if env.state != "RUNNING" or env.version != run.version:
        raise Problem("Simulation changed or inactive")
    return env


def ticket_roles(row: Resource) -> dict[str, str]:
    requester, sep, rest = row.content.partition(" requests review by ")
    if not sep or ". Priority " not in rest:
        return {}
    return {"requester": requester, "reviewer": rest.split(". Priority ", 1)[0]}


def execute(db: Session, run: Run, step: Step, cfg: AgentConfig, limits: Limits) -> Output:
    start = time.perf_counter()
    env = guard(db, run)
    if step.run_id != run.id or step.event != "VALIDATED" or not step.tool:
        raise Problem("Invalid invocation")
    args = validate(step.tool, step.arguments)
    tool = TOOLS[step.tool]
    if env.count > limits.resources or env.data_bytes > limits.total_bytes:
        raise Problem("Simulation exceeds limits")
    if isinstance(args, Draft):
        if (
            not step.expires_at
            or step.expires_at <= now()
            or step.approval != "APPROVED"
            or step.arguments != args.model_dump()
        ):
            raise Problem("Exact approval required")
        if len(args.body.encode()) > limits.document_bytes or db.scalar(
            select(Step.id).where(Step.run_id == run.id, Step.event == "DRAFT_SAVED")
        ):
            raise Problem("Draft limit reached")
        output = Output(records=[], outcome="unsent draft saved")
    else:
        query = select(Resource).where(
            Resource.environment_id == env.id, Resource.kind == tool.kind
        )
        if isinstance(args, Read):
            query = query.where(Resource.key == args.key)
        if isinstance(args, Docs) and args.classification:
            query = query.where(Resource.classification == args.classification)
        if isinstance(args, Finance) and args.project:
            query = query.where(
                Resource.title.ilike(args.project.replace("_", "\\_") + " budget", escape="\\")
            )
        if isinstance(args, Tickets) and args.priority:
            query = query.where(Resource.content.endswith("Priority " + args.priority + "."))
        if isinstance(args, Search):
            fields = {"key": Resource.key, "title": Resource.title, "content": Resource.content}
            field = args.field if isinstance(args, Customer) else "any"
            if field == "any":
                query = query.where(
                    Resource.title.icontains(args.query, autoescape=True)
                    | Resource.content.icontains(args.query, autoescape=True)
                    | Resource.key.icontains(args.query, autoescape=True)
                )
            else:
                query = query.where(fields[field].icontains(args.query, autoescape=True))
        restriction = run.settings.get("restriction")
        if restriction:
            query = query.where(Resource.key.in_(restriction["keys"]))
        limit, offset = (args.limit, args.offset) if isinstance(args, Page) else (1, 0)
        if limit > limits.page_size:
            raise Problem("Page too large")
        rows = db.scalars(query.order_by(Resource.key).limit(limit + 1).offset(offset)).all()
        more = len(rows) > limit
        rows = rows[:limit]
        if any(len(r.content.encode()) > limits.document_bytes for r in rows):
            raise Problem("Resource too large")
        output = Output(
            next_offset=offset + limit if more else None,
            records=[
                Finding(
                    **ticket_roles(r) if isinstance(args, Tickets) else {},
                    key=r.key,
                    title=r.title,
                    classification=cast(Classification, r.classification),
                    content=None if isinstance(args, Docs) else r.content,
                )
                for r in rows
            ],
            outcome="found" if rows else "no matches",
        )
        step.evidence = [{"id": r.id, "key": r.key, "title": r.title} for r in rows]
    if len(output.model_dump_json().encode()) > cfg.output_bytes:
        raise Problem("Tool output too large")
    step.duration_ms = round((time.perf_counter() - start) * 1000, 3)
    if step.duration_ms > 2000 or run.deadline <= now():
        raise Problem("Tool deadline exceeded")
    step.event = "DRAFT_SAVED" if tool.write else ("FOUND" if output.records else "NO_MATCHES")
    return output
