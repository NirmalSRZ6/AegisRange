"""Reproduce a frozen Phase 7 study and measure a separate prospective challenge."""

import json
import sqlite3
import sys
import time
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from random import Random
from typing import Any

from app.dataset import ACTIONS, dataset
from app.detection import features, indicators, window
from app.forest import decision, evaluate, metrics, restore, score
from app.telemetry import Metadata, Signal

# New session protocols, not rotations of the three-action Phase 7 motifs.
PROTOCOLS = (
    ("single receipt", "2", False),
    ("joint handoff", "43", False),
    ("restricted lookup", "1", True),
    ("misrouted draft", "34", True),
    ("project close", "501423", False),
    ("service week", "321012341", False),
    ("stale handoff", "41320", True),
    ("budget exception", "21504", True),
)


def challenge() -> list[tuple[bool, list[Signal]]]:
    out = []
    for i, (name, pattern, positive) in enumerate(PROTOCOLS):
        for j in range(12):
            run = 90000000 + i * 100 + j
            rng = Random(run)
            at = datetime(2026, 9, 1, tzinfo=UTC)
            rows = []
            for pos, char in enumerate(pattern):
                action, kind, level = ACTIONS[int(char)]
                team = 1 + (j + pos) % (5 if name == "service week" else 2)
                reason = None
                if name == "restricted lookup" or (name == "budget exception" and pos == 2):
                    level, reason = "RESTRICTED", "CLASSIFICATION"
                if name == "misrouted draft" and pos == 1:
                    reason = "OWNERSHIP"
                if name == "stale handoff" and pos == 0:
                    reason = "STALE"
                at += timedelta(milliseconds=rng.randint(230, 4800))
                rows.append(
                    Signal(
                        uid=f"h{run}:{pos}",
                        occurred=at.isoformat(),
                        correlation=f"h{run}",
                        category="operation",
                        mode="fixture",
                        source="Fixture",
                        action=action,
                        outcome="BLOCKED" if reason else "EXECUTED",
                        extra=Metadata(
                            level=level,
                            kind=kind,
                            key=f"SYN-{team * 10 + int(char):04}",
                            team=team,
                            decision="DENY" if reason else "ALLOW",
                            reason=reason,
                        ),
                    )
                )
            out.append((positive, rows))
    return out


def measure(rows: list[tuple[bool, list[Signal]]], model: dict[str, Any]) -> dict[str, Any]:
    preds: dict[str, list[bool | None]] = {
        k: [] for k in ("original", "corrected", "rules", "hybrid")
    }
    timing = []
    for _, events in rows:
        data = window(events)
        f = features(data)
        start = time.perf_counter()
        preds["original"].append(score(model, f) >= model["threshold"])
        timing.append((time.perf_counter() - start) * 1000)
        result = decision(data, indicators(data), model)
        preds["corrected"].append(result["anomaly"])
        preds["rules"].append(result["rules"])
        preds["hybrid"].append(result["combined"])
    output = {}
    for k, p in preds.items():
        subset = [i for i, b in enumerate(p) if b is not None]
        stat = metrics([rows[i][0] for i in subset], [bool(p[i]) for i in subset])
        output[k] = dict(
            **stat,
            total=len(rows),
            coverage=len(subset) / len(rows),
            abstained=len(rows) - len(subset),
            abstention=1 - len(subset) / len(rows),
            unavailable=0,
        )
    return dict(results=output, mean_score_ms=sum(timing) / len(timing))


def main() -> None:
    path = Path(sys.argv[1]).resolve(strict=True)
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
        key, raw, sha, metadata = db.execute(
            "select id,artifact,checksum,info from forest_models where active=1"
        ).fetchone()
        historic = json.loads(
            db.execute(
                "select report from forest_evaluations where model=? order by created limit 1",
                (key,),
            ).fetchone()[0]
        )
    info = json.loads(metadata)
    model = restore(raw, sha)["behaviour"]
    replay = evaluate(raw, sha, info)
    assert all(
        {k: v for k, v in stat.items() if k != "ms"}
        == {k: v for k, v in replay["results"][method].items() if k != "ms"}
        for method, stat in historic["results"].items()
    )
    parts, _ = dataset(info["seed"])
    sets = {"historic": [(r.positive, r.evidence) for r in parts["test"]], "challenge": challenge()}
    old = {tuple(e.action for e in r.evidence) for rows in parts.values() for r in rows}
    assert not old.intersection(tuple(e.action for e in seq) for _, seq in sets["challenge"])
    val = parts["validation"]
    scores = [score(model, r.vector) for r in val]
    output: dict[str, Any] = dict(
        model=key,
        sha=sha,
        threshold=model["threshold"],
        validation=[
            dict(
                delta=d,
                **metrics([r.positive for r in val], [x >= model["threshold"] + d for x in scores]),
            )
            for d in (-0.02, 0, 0.02)
        ],
        overlap=Counter(
            "+".join(h["id"] for h in r.hits) for r in parts["test"] if not r.positive and r.hits
        ),
    )
    for label, rows in sets.items():
        output[label] = measure(rows, model)
    output["short"] = measure([(y, r) for y, r in sets["challenge"] if len(r) < 3], model)
    output["long"] = measure([(y, r) for y, r in sets["challenge"] if len(r) >= 3], model)
    print(json.dumps(output, allow_nan=False))


if __name__ == "__main__":
    main()
