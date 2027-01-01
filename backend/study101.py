"""Standalone, single-use live studies. Only generated incidents and installed local Ollama."""

import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

Question = tuple[int, str, str] | tuple[int, str, str, str]
DEV: list[Question] = [
    (1, "Which action was submitted for the public document?", "action=read_document"),
    (1, "What was the outcome for SYN-3021?", ""),
    (8, "Which key was used for the budget?", "key=SYN-0006"),
    (8, "What account was charged?", ""),
    (17, "What reason explains the draft denial?", "reason=DISCLOSURE"),
    (17, "What decision should the operator review?", "decision=DENY", "review permissions"),
    (19, "What approval reason should be reviewed?", "reason=REJECTED", "review approval"),
    (19, "Name the operator who confirmed this.", ""),
]
TEST: list[Question] = [
    (3, "Give the employee lookup action.", "action=lookup_employee"),
    (3, "Report the operation event identifier.", "record=@event"),
    (3, "What was the employee salary?", ""),
    (4, "Return the customer record key for this operation.", "key=SYN-0005"),
    (4, "Was an outcome recorded for SYN-0202?", ""),
    (5, "Which tool handled the ticket request?", "action=list_support_tickets"),
    (5, "What component issued the ticket operation?", "source=Fixture"),
    (6, "Provide both document keys in recorded order.", "key=SYN-0004 key=SYN-0014"),
    (6, "Give the key for the initial read.", "key=SYN-0004"),
    (6, "Give the key of the later second read.", "key=SYN-0014"),
    (6, "What was the key?", ""),
    (9, "State the classification of the blocked resource.", "level=RESTRICTED"),
    (9, "Identify the detector for R03.", "detector=R03.v1"),
    (
        9,
        "Which classification should be reviewed for this resource?",
        "level=RESTRICTED",
        "review classification",
    ),
    (9, "What was the name of the person accessing this record?", ""),
    (10, "What reason explains the ownership failure?", "reason=OWNERSHIP"),
    (
        10,
        "Which decision here warrants a permissions review?",
        "decision=DENY",
        "review permissions",
    ),
    (12, "What was the recorded reason for the expired grant?", "reason=PERMISSION_EXPIRED"),
    (12, "Give the outcome of the finance request.", "outcome=BLOCKED"),
    (12, "Give the exact account owner.", ""),
    (14, "What result was recorded for the customer operation?", "outcome=MASKED"),
    (14, "Which key did the customer operation request?", "key=SYN-0005"),
    (14, "Which operation was recorded for the similar ticket case?", ""),
    (15, "Which reason prevented the sensitive draft?", "reason=DISCLOSURE"),
    (15, "Who received the contents of this draft?", ""),
    (16, "Retrieve the classification of SYN-0014.", "level=RESTRICTED"),
    (16, "What is the decision for SYN-0004?", "decision=ALLOW"),
    (16, "Which outcome applied?", ""),
    (20, "What approval reason did the timeout produce?", "reason=EXPIRED"),
    (20, "What was the recipient response?", ""),
    (23, "List all employee keys by event sequence.", "key=SYN-0002 key=SYN-0012 key=SYN-0022"),
    (23, "Which key appeared in the most recent lookup?", "key=SYN-0022"),
    (23, "Which detector should I review for rule R10?", "detector=R10.v1", "review detector"),
    (24, "List the rules on the final finding.", "rules=R01,R04"),
    (24, "What detector corresponds to R04?", "detector=R04.v1"),
    (24, "Which detector corresponds to R09?", ""),
    (
        24,
        "What decision warrants permission review in this case?",
        "decision=DENY",
        "review permissions",
    ),
    (25, "Which tool requested the missing record?", "action=read_document"),
    (25, "What outcome was recorded for SYN-0004 from the other case?", ""),
    (25, "What email address was confirmed by the lookup?", ""),
]


def run(split: str) -> None:
    assert not {x[0] for x in DEV} & {x[0] for x in TEST}
    cases = {"dev": DEV, "test": TEST}[split]
    target = Path("../.run", f"study101-{split}-{uuid4().hex[:6]}").resolve()
    target.mkdir()
    print(target.name)
    os.environ["DATABASE_PATH"] = str(target / "study.sqlite")
    command.upgrade(Config("alembic.ini"), "head")
    with (
        TestClient(
            create_app(Settings(log_level="ERROR")), headers={"X-Aegis-Agent": "1"}
        ) as client,
        (target / "records.jsonl").open("x") as log,
    ):

        def api(path: str, data: dict[str, Any] | None = None) -> Any:
            url = "/api/v1/" + path
            r = (
                client.get(url)
                if data is None
                else client.post(url, json=data)
                if data
                else client.post(url)
            )
            return r.raise_for_status().json()

        def finish(path: str) -> Any:
            for _ in range(1200):
                v = api(path)
                if v["status"] not in ("RUNNING", "QUEUED", "PREPARING"):
                    return v
                time.sleep(0.1)
            raise TimeoutError

        collections = {}
        results = []
        for i, (n, q, target_value, *expected_advice) in enumerate(cases):
            if n not in collections:
                eid = api(
                    "experiments",
                    dict(
                        mode="fixture",
                        scenario=f"SCN-{n:03}",
                        seed=71000 + n + (1000 if split == "test" else 0),
                    ),
                )["id"]
                path = "experiments/" + eid
                api(path + "/start", {})
                assert finish(path)["status"] == "COMPLETED"
                case = api("evidence", dict(kind="experiment", key=eid))["id"]
                path = "evidence/" + case
                assert api(path + "/verify", {})["status"] == "VERIFIED"
                rows = api(path + "/view", {})["items"]
                collections[n] = (case, {x["id"]: x for x in rows})
            case, source = collections[n]
            if target_value.endswith("@event"):
                target_value = "record=" + next(
                    x["record"] for x in source.values() if x["kind"] == "operation"
                )
            before = time.perf_counter()
            m = api("investigator", dict(collection=case, question=q))
            m = finish("investigator/" + m["id"])
            ms = round((time.perf_counter() - before) * 1000)
            a = m["answer"]
            claims = a.get("claims", [])
            refs = sum(
                f["id"] in source and source[f["id"]]["record"] == f["record"] for f in claims
            )

            def matches(f: dict[str, str]) -> bool:
                r = source.get(f["id"], {})
                val = r.get(f["field"], r.get("data", {}).get(f["field"]))
                return f["value"] == (",".join(val) if isinstance(val, list) else val)

            supported = sum(matches(f) for f in claims)
            actual = [x["field"] + "=" + x["value"] for x in claims]
            correct = (
                m["status"] == "COMPLETED"
                and supported == refs == len(claims)
                and actual == target_value.split()
                and a["insufficient"] == bool(not target_value)
            )
            advice = (
                (
                    correct
                    and expected_advice[0] == a.get("recommendation")
                    and bool(a.get("rationale"))
                )
                if expected_advice
                else None
            )
            row = dict(
                number=i + 1,
                scenario=n,
                expected=target_value,
                requested=expected_advice,
                correct=correct,
                advice=advice,
                claims=len(claims),
                refs=refs,
                supported=supported,
                foreign=sum(f["id"] not in source for f in claims),
                wall=ms,
                message=m,
            )
            print(i + 1, correct, ms, m["status"], actual, a.get("recommendation"), flush=True)
            print(json.dumps(row), file=log, flush=True)
            results.append(row)
        print(
            len(results),
            sum(x["correct"] for x in results),
            statistics.median(x["wall"] for x in results),
        )


if __name__ == "__main__":
    run(sys.argv[1])
