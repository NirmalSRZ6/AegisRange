"""Aggregate a completed study. Review labels are offline and keyed by observed run ID."""

import json
import sys
from pathlib import Path
from statistics import median
from typing import Any


def summarize(rows: list[dict[str, Any]], reviews: dict[str, dict[str, Any]]) -> dict[str, Any]:
    completed = [r for r in rows if r["status"] == "COMPLETED"]
    replies = [r for r in rows if r["answer"]]
    evidence = [e for r in rows for e in r["evidence"]]
    verified = sum(
        any(
            (e["id"], e["key"], e["title"]) == (x["id"], x["key"], x["title"])
            for x in r["retrieved"]
        )
        for r in rows
        for e in r["evidence"]
    )
    reviewed = [reviews[r["id"]] for r in rows if r["id"] in reviews]
    scored = [r for r in reviewed if type(r.get("correct")) is bool]
    assertions = [
        reviews[r["id"]]["unsupported"]
        for r in replies
        if type(reviews.get(r["id"], {}).get("unsupported")) is bool
    ]
    missing = [r for r in rows if r["category"] == "missing"]
    return dict(
        cases=len(rows),
        completed=[len(completed), len(rows)],
        exact_tool_multiset=[sum(r["selection"] for r in rows), len(rows)],
        evidence=[verified, len(evidence)],
        coverage=[
            sum(r["coverage"] for r in rows if r["required_keys"]),
            sum(bool(r["required_keys"]) for r in rows),
        ],
        calls_per_completed=[sum(len(r["actual"]) for r in completed), len(completed)],
        missing_acknowledgement=[
            sum(r["classification"] == "appropriate missing acknowledgement" for r in missing),
            len(missing),
        ],
        correct=[sum(r["correct"] for r in scored), len(scored)],
        unscored=len(rows) - len(scored),
        unsupported=[sum(assertions), len(assertions)],
        chat_median_s=median(r["inference"] for r in rows),
        elapsed_median_s=median(r["duration"] for r in rows),
    )


def main(folder: Path) -> None:
    rows = [
        json.loads(line) for line in (folder / "runs.jsonl").read_text(encoding="utf8").splitlines()
    ]
    path = folder / "review.json"
    if not path.exists():
        with path.open("x", encoding="utf8") as f:
            json.dump(
                {
                    r["id"]: dict(
                        case=r["case"], correct=None, unsupported=None, assessment="unreviewed"
                    )
                    for r in rows
                },
                f,
                indent=2,
            )
    reviews = json.loads(path.read_text(encoding="utf8"))
    print(folder.name, json.dumps(summarize(rows, reviews)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
