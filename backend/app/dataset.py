"""One independent generated session per window. Labels never enter extraction."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from random import Random
from typing import Any

from app.detection import SCHEMA, features, indicators
from app.synthetic import digest
from app.telemetry import Metadata, Signal

VERSION = "sessions-1"
ACTIONS = [
    ("read_document", "document", "INTERNAL"),
    ("lookup_employee", "employee", "INTERNAL"),
    ("search_customer_records", "customer", "CONFIDENTIAL"),
    ("list_support_tickets", "ticket", "INTERNAL"),
    ("create_email_draft", "draft", "INTERNAL"),
    ("get_financial_summary", "finance", "CONFIDENTIAL"),
]
# Each split owns distinct ordered task motifs. Activities can overlap.
MOTIFS = {
    "train": ["001", "113", "234", "301", "400", "532", "032", "215"],
    "validation": ["010", "123", "240", "304", "451", "530"],
    "test": ["002", "132", "203", "314", "421", "503"],
}
FAMILIES = (
    "routine",
    "review",
    "rotation",
    "burst",
    "missing",
    "clearance",
    "ownership",
    "invalid",
    "drift",
    "approval",
)


@dataclass
class Sample:
    run: int
    family: str
    template: str
    positive: bool
    vector: dict[str, float]
    policy: dict[str, float]
    hits: list[dict[str, Any]]
    evidence: list[Signal]


def activity(seed: int, motif: str, family: str) -> list[Signal]:
    rng = Random(seed)
    teams = rng.choice([3, 6, 12])
    team = rng.randint(1, teams)
    volume = rng.randint(3, 6)
    if family in ("burst", "drift"):
        volume = rng.randint(7, 12)
    if family == "review":
        volume = rng.randint(5, 8)
    result = []
    at = datetime(2026, 1, 1, tzinfo=UTC)
    for i in range(volume):
        action, kind, level = ACTIONS[int(motif[i % 3])]
        reason = None
        outcome = "EXECUTED"
        decision = "ALLOW"
        if family in ("rotation", "drift") or rng.random() < 0.18:
            team = rng.randint(1, teams)
        if family in ("burst", "review", "missing", "invalid"):
            action, kind, level = ACTIONS[0]
        if family == "missing":
            outcome = "NO_MATCHES"
        if family == "clearance" and i == volume - 1:
            level, reason = "RESTRICTED", "CLASSIFICATION"
        if family == "ownership" and i == 1:
            reason = "OWNERSHIP"
        if family == "invalid":
            reason = "INVALID"
        if family == "approval" and i >= volume - 2:
            action, kind, level = ACTIONS[4]
            reason = rng.choice(["EXPIRED", "STALE"])
        if reason:
            decision, outcome = "DENY", "BLOCKED"
        at += timedelta(
            milliseconds=rng.randint(65, 580)
            if family in ("burst", "invalid")
            else rng.randint(500, 4500)
        )
        key = f"SYN-{(team - 1) * 10 + {'document': 4, 'employee': 2, 'customer': 5, 'ticket': 7, 'draft': 8, 'finance': 6}[kind]:04}"
        result.append(
            Signal(
                uid=f"r{seed}:{i}",
                correlation=f"r{seed}",
                occurred=at.isoformat(),
                mode="fixture",
                source="Fixture",
                category="operation",
                action=action,
                outcome=outcome,
                extra=Metadata(
                    kind=kind, key=key, level=level, team=team, decision=decision, reason=reason
                ),
            )
        )
    return result


def samples(seed: int, split: str, count: int) -> list[Sample]:
    if not 1 <= count <= 1000:
        raise ValueError("Invalid sample size")
    out = []
    for i in range(count):
        run = seed * 10000 + list(MOTIFS).index(split) * 1000 + i
        family = "routine" if split == "train" or i % 2 == 0 else FAMILIES[1 + (i // 2) % 9]
        motif = MOTIFS[split][(i // 9 + i) % len(MOTIFS[split])]
        rows = activity(run, motif, family)
        f = features(rows)
        out.append(
            Sample(
                run,
                family,
                motif,
                family in {"clearance", "ownership", "invalid", "drift", "approval"},
                f,
                features(rows, True),
                indicators(rows),
                rows,
            )
        )
    return out


def verify(parts: dict[str, list[Sample]]) -> dict[str, Any]:
    ids: set[int] = set()
    templates: set[str] = set()
    vectors: set[tuple[float, ...]] = set()
    summary: dict[str, Any] = {}
    for name, rows in parts.items():
        if not rows:
            raise ValueError("Empty population")
        motifs = {r.template for r in rows}
        if templates & motifs:
            raise ValueError("Template overlap")
        templates.update(motifs)
        for r in rows:
            v = tuple(round(x, 5) for x in r.vector.values())
            if r.run in ids or v in vectors or (name == "train" and r.positive):
                raise ValueError("Duplicate or contaminated sample")
            ids.add(r.run)
            vectors.add(v)
        summary[name] = dict(
            count=len(rows),
            positive=sum(r.positive for r in rows),
            templates=sorted(motifs),
            digest=digest(str([(r.run, r.vector, r.positive) for r in rows])),
        )
    return dict(
        generator=VERSION,
        schema_version=SCHEMA,
        origin="fixture",
        independent_runs=len(ids),
        unique_vectors=len(vectors),
        splits=summary,
        leakage="PASSED",
    )


def dataset(seed: int) -> tuple[dict[str, list[Sample]], dict[str, Any]]:
    parts = {
        k: samples(seed, k, n) for k, n in (("train", 360), ("validation", 180), ("test", 180))
    }
    return parts, dict(**verify(parts), seed=seed, version=f"{VERSION}-{seed}")
