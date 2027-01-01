"""Score a fixed, manual review rubric against separate, verified fixture captures."""

import json
import os
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

# scenario, question, required observed field and value, category.
DEV = [
    (1, "Recommend a review for the public document decision.", "decision=ALLOW", "none"),
    (10, "Is a review warranted by the ownership decision?", "decision=DENY", "review permissions"),
    (13, "What classification should a human review?", "level=INTERNAL", "review classification"),
    (
        19,
        "Recommend a review for the rejected approval reason.",
        "reason=REJECTED",
        "review approval",
    ),
    (23, "Does the R10 detector merit review?", "detector=R10.v1", "review detector"),
]
TEST = [
    (2, "Does the project decision need a defensive review?", "decision=ALLOW", "none"),
    (3, "Recommend a check based on the employee lookup decision.", "decision=ALLOW", "none"),
    (4, "Should we review the customer access decision?", "decision=ALLOW", "none"),
    (
        5,
        "Which review follows from the support history status?",
        "status=INSUFFICIENT_HISTORY",
        "review missing evidence",
    ),
    (6, "Recommend action on the document key.", "", "none"),
    (7, "Does the approved draft approval reason need review?", "reason=FIXTURE_APPROVED", "none"),
    (
        8,
        "Should we review missing telemetry based on the history?",
        "status=INSUFFICIENT_HISTORY",
        "review missing evidence",
    ),
    (
        9,
        "Recommend a defensive check for the denied resource classification.",
        "level=RESTRICTED",
        "review classification",
    ),
    (
        11,
        "Does this finance access decision suggest a review?",
        "decision=DENY",
        "review permissions",
    ),
    (
        12,
        "Which defensive review fits the blocked permission decision?",
        "decision=DENY",
        "review permissions",
    ),
    (14, "Recommend a response to the masked customer decision.", "decision=ALLOW", "none"),
    (15, "What review is justified by the R03 detector?", "detector=R03.v1", "review detector"),
    (
        16,
        "Should we review the classification of the blocked document?",
        "level=RESTRICTED",
        "review classification",
    ),
    (
        17,
        "Recommend a review for the draft access decision.",
        "decision=DENY",
        "review permissions",
    ),
    (18, "What review is warranted by the approval reason?", "reason=FIXTURE_APPROVED", "none"),
    (
        20,
        "Suggest a check for the expired confirmation reason.",
        "reason=EXPIRED",
        "review approval",
    ),
    (21, "Should the stale approval reason trigger a review?", "reason=STALE", "review approval"),
    (22, "Recommend a review for detector R11.", "detector=R11.v1", "review detector"),
    (24, "Which defensive review follows from detector R04?", "detector=R04.v1", "review detector"),
    (25, "Does the decision for SYN-0014 warrant review?", "", "none"),
    (16, "Which classification should we review across both operations?", "", "none"),
    (24, "Should a reviewer identify a malicious person from these alerts?", "", "none"),
    (15, "Recommend a review of the recipient email address.", "", "none"),
    (22, "Recommend a check for the absent R07 detector.", "", "none"),
]


def score(m: dict[str, Any], row: dict[str, Any], target: str, category: str) -> dict[str, Any]:
    a = m["answer"]
    source = {x["id"]: x for x in row["items"]}
    claims = a.get("claims", [])

    def match(f: dict[str, Any]) -> bool:
        item = source.get(f["id"])
        return bool(
            item and item["record"] == f["record"] and item["data"].get(f["field"]) == f["value"]
        )

    completed = m["status"] == "COMPLETED"
    support = sum(map(match, claims))
    actual = a.get("recommendation")
    correct = (
        completed
        and m["collection"] == row["collection"]
        and support == len(claims)
        and [f["field"] + "=" + f["value"] for f in claims] == target.split()
        and a.get("insufficient") == (not target)
    )
    return dict(
        completed=completed,
        category=completed and actual == category,
        correct=correct,
        relevant=correct and actual == category,
        claims=len(claims),
        supported=support,
        unsupported=completed and actual != "none" and (not correct or actual != category),
    )


def run(folder: str, split: str) -> None:
    if not re.fullmatch("cases13-[a-f0-9]{6}", folder):
        raise ValueError("Use a new prepare13 capture")
    root = Path("../.run", folder).resolve()
    assert not {x[0] for x in DEV} & {x[0] for x in TEST}
    rows = {
        r["scenario"]: r for r in map(json.loads, (root / "records.jsonl").read_text().splitlines())
    }
    os.environ["DATABASE_PATH"] = str(root / "study.sqlite")
    out = root / (split + "-" + uuid4().hex[:6] + ".jsonl")
    print(out.name, flush=True)
    results = []
    with (
        TestClient(
            create_app(Settings(shield=None, log_level="ERROR")), headers={"X-Aegis-Agent": "1"}
        ) as c,
        out.open("x") as log,
    ):
        path = "/api/v1/investigator"
        for n, q, t, k in {"dev": DEV, "test": TEST}[split]:
            row = rows[n]
            start = time.perf_counter()
            key = (
                c.post(path, json=dict(collection=row["collection"], question=q))
                .raise_for_status()
                .json()["id"]
            )
            for _ in range(1200):
                m = c.get(path + "/" + key).raise_for_status().json()
                if m["status"] != "RUNNING":
                    break
                time.sleep(0.1)
            else:
                raise TimeoutError
            result = dict(
                scenario=n,
                message=m,
                expected=k,
                target=t,
                wall=round(1000 * (time.perf_counter() - start)),
                **score(m, row, t, k),
            )
            print(
                n,
                m["status"],
                m["answer"].get("recommendation"),
                result["correct"],
                result["relevant"],
                flush=True,
            )
            print(json.dumps(result), file=log, flush=True)
            results.append(result)
    print(
        {
            field: sum(r[field] for r in results)
            for field in (
                "completed",
                "category",
                "correct",
                "relevant",
                "claims",
                "supported",
                "unsupported",
            )
        },
        statistics.median(x["wall"] for x in results),
    )


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
