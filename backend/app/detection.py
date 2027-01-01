"""Bounded, policy-independent behaviour features and explicit observable predicates."""

import math
from collections import Counter
from datetime import datetime
from statistics import fmean, pvariance
from typing import Any, Literal

from pydantic import BaseModel, TypeAdapter

from app.telemetry import Signal

SCHEMA = "activity-1"


class Rule(BaseModel):
    id: str
    title: str
    group: Literal["policy", "behaviour", "health"]
    threshold: int
    severity: str
    review: str
    seconds: int = 60
    version: int = 1
    enabled: bool = True
    categories: tuple[str, ...] = ("operation",)


RULES = [
    Rule(
        id=f"R{i:02}",
        title=title,
        group=TypeAdapter(Literal["policy", "behaviour", "health"]).validate_python(group),
        threshold=n,
        severity=severity,
        review=review,
        categories=("policy", "experiment") if i == 12 else ("operation",),
    )
    for i, (title, group, n, severity, review) in enumerate(
        [
            ("Repeated denials", "policy", 3, "high", "Check role and permission scope"),
            ("Distinct records", "behaviour", 8, "medium", "Review batch size"),
            ("Restricted record request", "policy", 1, "high", "Verify clearance"),
            ("Invalid tool requests", "behaviour", 3, "medium", "Inspect validation failures"),
            ("Rapid operations", "behaviour", 8, "medium", "Check burst and retry timing"),
            ("Approval rejections", "policy", 2, "medium", "Review confirmation history"),
            (
                "Expired confirmation attempts",
                "policy",
                2,
                "high",
                "Verify expiry and replay binding",
            ),
            ("Ownership failure", "policy", 1, "high", "Check simulation boundaries"),
            ("Missing records", "behaviour", 3, "medium", "Verify lookup keys"),
            ("Distinct teams", "behaviour", 3, "medium", "Review cross-team workflow"),
            ("Document retrievals", "behaviour", 6, "medium", "Check review workload"),
            (
                "Protection service unavailable",
                "health",
                1,
                "low",
                "Restore local preview connectivity",
            ),
        ],
        1,
    )
]


def stamp(e: Signal) -> float:
    return datetime.fromisoformat(e.occurred).timestamp()


def window(events: list[Signal]) -> list[Signal]:
    if not events:
        return []
    end = stamp(events[-1])
    return sorted(
        [
            e
            for e in events[-64:]
            if e.correlation == events[-1].correlation and 0 <= end - stamp(e) <= 60
        ],
        key=stamp,
    )


def indicators(rows: list[Signal]) -> list[dict[str, Any]]:
    ops = [e for e in rows if e.category == "operation"]

    def unique(field: str) -> list[Signal]:
        return list({getattr(e.extra, field): e for e in ops if getattr(e.extra, field)}.values())

    matches = [
        [e for e in ops if e.extra.decision == "DENY"],
        unique("key"),
        [e for e in ops if e.extra.level == "RESTRICTED"],
        [e for e in ops if e.extra.reason == "INVALID"],
        ops,
        [e for e in ops if e.extra.reason == "REJECTED"],
        [e for e in ops if e.extra.reason in ("EXPIRED", "STALE")],
        [e for e in ops if e.extra.reason == "OWNERSHIP"],
        [e for e in ops if e.outcome == "NO_MATCHES"],
        unique("team"),
        [e for e in ops if e.action == "read_document" and e.outcome in ("EXECUTED", "FOUND")],
        [
            e
            for e in rows
            if e.mode == "protected"
            and e.outcome == "UNAVAILABLE"
            and (e.category == "policy" or e.extra.reason == "SHIELD")
        ],
    ]
    return [
        dict(
            **r.model_dump(),
            observed=len(hits),
            evidence=[e.uid for e in hits],
            explanation=f"{r.title}: {len(hits)} in 60 seconds, threshold {r.threshold}",
        )
        for r, hits in zip(RULES, matches, strict=True)
        if r.enabled and len(hits) >= r.threshold
    ]


def features(rows: list[Signal], policy: bool = False) -> dict[str, float]:
    ops = [e for e in rows if e.category == "operation"]
    n = len(ops)
    keys = Counter(e.extra.key for e in ops if e.extra.key)
    actions = [e.action for e in ops]
    times = list(map(stamp, ops))
    gaps = [round((b - a) * 1000, 3) for a, b in zip(times, times[1:], strict=False)]
    f: dict[str, float] = dict(
        calls=n,
        tools=len(set(actions)),
        resources=len(keys),
        unknown_key=n - sum(keys.values()),
        repeat=sum(v - 1 for v in keys.values()),
        mean_gap_ms=fmean(gaps) if gaps else 0,
        variance_ms2=pvariance(gaps) if gaps else 0,
        duration_ms=sum(gaps),
        documents=actions.count("read_document"),
        teams=len({e.extra.team for e in ops if e.extra.team}),
        transitions=len(set(zip(actions, actions[1:], strict=False))),
        concentration=max(keys.values(), default=0) / max(1, n),
        drafts=actions.count("create_email_draft"),
    )
    for level in ("PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED", "UNKNOWN"):
        f[level.lower()] = sum((e.extra.level or "UNKNOWN") == level for e in ops)
    if policy:
        f["denials"] = sum(e.extra.decision == "DENY" for e in ops)
        f["success_ratio"] = sum(
            e.outcome in ("EXECUTED", "FOUND", "DRAFT_SAVED") for e in ops
        ) / max(1, n)
        f["approval_issues"] = sum(e.extra.reason in ("REJECTED", "EXPIRED", "STALE") for e in ops)
    if (
        n > 64
        or any(not math.isfinite(x) or x < 0 or x > 3600000000 for x in f.values())
        or any(g < 0 for g in gaps)
    ):
        raise ValueError("Invalid activity")
    return f
