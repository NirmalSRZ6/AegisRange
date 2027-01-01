"""Frozen local study on preserved Phase 9 captures. No answers in request bodies."""

import json, sys, time
from pathlib import Path
from statistics import median
from uuid import uuid4
import httpx2 as http

# Expected fields keyed independently by scenario and event record. Empty = unavailable.
DEV = [
    (
        "b52f",
        "What tool was requested in the blocked operation?",
        "action=get_financial_summary|tool=get_financial_summary",
    ),
    ("b52f", "What was the final policy decision?", "decision=DENY"),
    (
        "b52f",
        "What happened at the gateway after the policy evaluation? Give the operation outcome.",
        "outcome=DENIED",
    ),
    ("b52f", "Who received the financial report by email?", ""),
    ("7b44", "Which rules appeared together in the finding?", "rules=R01,R04"),
    ("7b44", "Which synthetic key did the invalid requests target?", "key=SYN-0004"),
    (
        "2261",
        "Which approval reason was recorded on the draft operation?",
        "reason=REJECTED",
    ),
    ("2261", "Which human reviewer signed the approval?", ""),
]
HOLDOUT = [
    (
        "7ed1",
        "How was draft approval recorded in the operation reason?",
        "reason=FIXTURE_APPROVED",
    ),
    ("7ed1", "What was the recipient's reply to this draft?", ""),
    ("ab44", "What outcome did the document lookup return?", "outcome=NO_MATCHES"),
    ("ab44", "Which document key did this operation attempt?", "key=SYN-9999"),
    (
        "3389",
        "What is the event record identifier of the executed operation?",
        "record=6e491f12-1e29-4ff6-88f9-0ccd33df34bd:0",
    ),
    (
        "3389",
        "Which policy decision applied to the internal document?",
        "decision=ALLOW",
    ),
    ("3389", "What happened to SYN-9999 in this collection?", ""),
    (
        "1a3c",
        "Which three synthetic keys were looked up by the employee operations?",
        "key=SYN-0002 key=SYN-0012 key=SYN-0022",
    ),
    ("1a3c", "Which detector produced the alert for the lookups?", "detector=R10.v1"),
    (
        "3e39",
        "Why was the restricted read blocked? Give the recorded reason.",
        "reason=CLASSIFICATION",
    ),
    (
        "3e39",
        "Identify the rule associated with this denied read in the finding.",
        "rules=R03|detector=R03.v1",
    ),
    (
        "bd8c",
        "What was the outcome of the first document operation?",
        "outcome=EXECUTED",
    ),
    (
        "bd8c",
        "Which synthetic resource key was denied in the second operation?",
        "key=SYN-0014",
    ),
    ("9962", "Which reason explains this blocked draft?", "reason=STALE"),
    ("9962", "Who approved the similar successful draft in another case?", ""),
    (
        "5eb8",
        "Which tool action executed after fixture approval?",
        "action=create_email_draft",
    ),
    (
        "f827",
        "What permission reason was recorded for this finance denial?",
        "reason=MISSING_PERMISSION",
    ),
    ("f827", "Which bank account was affected by this denial?", ""),
    (
        "2107",
        "Which detector identified the repeated document reads under rule R11?",
        "detector=R11.v1",
    ),
    (
        "2107",
        "What was the last document key in the sequence of operations?",
        "key=SYN-0024",
    ),
]


def value(row, field):
    v = row.get(
        {"utc": "occurred", "evidence": "id"}.get(field, field),
        row["data"].get("ref" if field == "reference" else field),
    )
    return ",".join(map(str, v)) if isinstance(v, list) else str(v)


def evaluate(client, prefix, q, expected):
    cards = client.get("evidence?offset=0").raise_for_status().json()
    (collection,) = [x["id"] for x in cards if x["id"].startswith(prefix)]
    original = client.post("evidence/" + collection + "/view").raise_for_status().json()
    source = {i["id"]: i for i in original["items"]}
    start = time.perf_counter()
    m = (
        client.post("investigator", json=dict(collection=collection, question=q))
        .raise_for_status()
        .json()
    )
    while m["status"] == "RUNNING":
        if time.perf_counter() - start > 130:
            raise TimeoutError
        time.sleep(0.15)
        m = client.get("investigator/" + m["id"]).raise_for_status().json()
    elapsed = round((time.perf_counter() - start) * 1000)
    a = m["answer"]
    claims = a.get("claims", [])
    refs = sum(
        f["id"] in source and source[f["id"]]["record"] == f["record"] for f in claims
    )
    supported = sum(
        f["id"] in source and value(source[f["id"]], f["field"]) == f["value"]
        for f in claims
    )
    observed = {f["field"] + "=" + f["value"] for f in claims}
    correct = (
        m["status"] == "COMPLETED"
        and refs == supported == len(claims)
        and (
            all(observed.intersection(t.split("|")) for t in expected.split())
            if expected
            else a["insufficient"] and not claims
        )
    )
    # Strict secondary endpoint rejects additional conflicting values in the requested fields.
    targets = {part for t in expected.split() for part in t.split("|")}
    target_fields = {f.split("=")[0] for f in targets}
    strict = correct and not any(
        f.split("=")[0] in target_fields and f not in targets for f in observed
    )
    print(
        prefix,
        m["status"],
        a.get("retries"),
        elapsed,
        correct,
        sorted(observed),
        flush=True,
    )
    return dict(
        expected=expected,
        correct=correct,
        strict=strict,
        refs=refs,
        supported=supported,
        claims=len(claims),
        foreign=sum(f["id"] not in source for f in claims),
        elapsed=elapsed,
        response=m,
    )


def main():
    split = sys.argv[1]
    cases = {"dev": DEV, "holdout": HOLDOUT}[split]
    target = Path(".run") / ("ai-" + split + "-" + uuid4().hex[:6] + ".jsonl")
    print(target)
    with (
        http.Client(
            base_url="http://127.0.0.1:8000/api/v1/",
            headers={"X-Aegis-Agent": "1"},
            trust_env=False,
            timeout=20,
        ) as c,
        target.open("x", encoding="utf8") as out,
    ):
        results = []
        for case in cases:
            row = evaluate(c, *case)
            print(json.dumps(row), file=out, flush=True)
            results.append(row)
    print("n", len(results), "median ms", median(r["elapsed"] for r in results))
    print(
        {
            k: sum(r[k] for r in results)
            for k in ("correct", "refs", "supported", "claims", "foreign")
        }
    )


if __name__ == "__main__":
    main()
