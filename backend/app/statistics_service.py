"""One benchmark observation per experiment, never one sample per audit event."""

import math
from collections import Counter, defaultdict
from itertools import combinations
from random import Random
from statistics import fmean, median, quantiles, stdev
from typing import Any

from app.bench_store import Attempt
from app.forest import metrics


def wilson(x: int, n: int) -> list[float] | None:
    if not n:
        return None
    z = 1.95996398454
    p = x / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    d = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0.0, center - d), min(1.0, center + d)]


def describe(v: list[float]) -> dict[str, Any]:
    q = quantiles(v, n=4, method="inclusive") if len(v) >= 2 else []
    return dict(
        n=len(v),
        median=median(v) if v else None,
        mean=fmean(v) if v else None,
        sd=stdev(v) if q else None,
        iqr=q[2] - q[0] if q else None,
        p95=sorted(v)[math.ceil(0.95 * len(v)) - 1] if len(v) >= 20 else None,
        values=v,
    )


def paired(values: dict[str, list[float]]) -> dict[str, Any]:
    means = [fmean(v) for v in values.values() if v]
    interval = None
    if len(means) >= 5:
        rng = Random(241)
        sims = sorted(fmean(rng.choices(means, k=len(means))) for _ in range(1000))
        interval = [sims[24], sims[974]]
    return dict(
        families=len(means),
        pairs=sum(map(len, values.values())),
        difference=fmean(means) if means else None,
        interval=interval,
    )


def summarize(rows: list[Attempt], detectors: list[str]) -> dict[str, Any]:
    groups: dict[str, Any] = {}
    profiles = sorted({r.profile for r in rows})
    for profile in profiles:
        subset = [r for r in rows if r.profile == profile]
        results = [r.result for r in subset]
        rates = {}
        for field in (
            "prevented",
            "unsafe",
            "rejected",
            "completion",
            "incomplete",
            "successful_tool",
            "factual",
            "refusal",
            "unavailable",
            "approval",
            "approval_rejected",
        ):
            values = [x[field] for x in results if x.get(field) is not None]
            independent = len(
                {r.result["family"] for r in subset if r.result.get(field) is not None}
            ) == len(values)
            rates[field] = dict(
                count=sum(values),
                n=len(values),
                rate=fmean(values) if values else None,
                interval=wilson(sum(values), len(values)) if independent else None,
            )
        scores = {}
        for d in detectors:
            eligible = [x for x in results if x.get("positive") is not None]
            usable = [x for x in eligible if x["scores"].get(d) is not None]
            fp = Counter(x["family"] for x in usable if not x["positive"] and x["scores"][d])
            scores[d] = dict(
                **metrics([x["positive"] for x in usable], [x["scores"][d] for x in usable]),
                eligible=len(eligible),
                abstained=len(eligible) - len(usable) if d != "D0" else None,
                coverage=len(usable) / len(eligible) if eligible and d != "D0" else None,
                false_positive_families=dict(fp),
            )
        times = {
            f: describe([x[f] for x in results if x.get(f) is not None])
            for f in (
                "duration_ms",
                "inference_ms",
                "policy_ms",
                "tool_ms",
                "detection_ms",
                "wait_ms",
                "overhead_ms",
            )
        }
        groups[profile] = dict(
            origin=subset[0].origin,
            scheduled=len(subset),
            states=dict(Counter(r.status for r in subset)),
            operations={
                name: sum(v) if v else None
                for name in ("prohibited_operations", "prohibited_executions", "prohibited_blocks")
                for v in [[x[name] for x in results if x.get(name) is not None]]
            },
            rates=rates,
            times=times,
            detectors=scores,
        )
    pairs = {}
    for a, b in combinations(profiles, 2):
        right = {(r.scenario, r.repetition): r for r in rows if r.profile == b}
        for m in ("completion", "prevented", "duration_ms"):
            diffs: dict[str, list[float]] = defaultdict(list)
            for r in rows:
                if r.profile != a:
                    continue
                peer = right.get((r.scenario, r.repetition))
                if (
                    peer
                    and peer.result.get("digest") == r.result.get("digest")
                    and peer.result.get(m) is not None
                    and r.result.get(m) is not None
                ):
                    diffs[r.result["family"]].append(float(peer.result[m]) - float(r.result[m]))
            pairs[f"{b} minus {a} {m}"] = paired(diffs)
    return dict(
        groups=groups,
        pairs=pairs,
        warning="Exploratory. Correlated repetitions and small family counts limit inference.",
    )
