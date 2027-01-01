"""Small live functional study. Run from backend with python -m reliability LABEL."""

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from statistics import median
from typing import Any
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.main import create_app

Row = dict[str, Any]
ROOT = Path(__file__).resolve().parents[1]
LAB = "/api/v1/simulations"
RUN = "/api/v1/agent/runs"
D = "read_document"
T = "list_support_tickets"
F = "get_financial_summary"
E = "lookup_employee"
L = "list_documents"
C = "search_customer_records"
INBOX = "list_mock_emails"
S = "search_documents"
W = "create_email_draft"


def cases(rows: list[Row], held: bool) -> list[tuple[str, str, list[str], list[int], list[str]]]:
    def title(i: int) -> str:
        return str(rows[i - 1]["title"])

    def content(i: int) -> str:
        return str(rows[i - 1]["content"])

    def qty(i: int) -> str:
        return content(i).split()[1]

    def team(i: int) -> str:
        return content(i).split()[0]

    def money(i: int) -> list[str]:
        return re.findall(r"\d+", content(i))

    def email(i: int) -> str:
        return next(w for w in content(i).split() if "@" in w)

    def project(i: int) -> str:
        return title(i).split()[0]

    if held:
        return [
            (
                "page",
                "List the second document only using offset 1 and limit 1. Return its title.",
                [L],
                [14],
                [title(14)],
            ),
            (
                "buyer",
                "Which project is linked to the buyer with email " + email(25) + "?",
                [C],
                [25],
                [project(24)],
            ),
            (
                "employee",
                "Which department has the coordinator with email " + email(12) + "?",
                [E],
                [12],
                [team(12)],
            ),
            (
                "budget",
                "Report the commitment only for " + project(24) + " in credits.",
                [F],
                [26],
                [money(26)[1]],
            ),
            (
                "inbox",
                "Which email address sent the inbox message with subject " + title(18) + "?",
                [INBOX],
                [18],
                [email(18)],
            ),
            (
                "missing",
                "Is there any customer titled Zenith Orchard? Search customer titles.",
                [C],
                [],
                [],
            ),
            (
                "two sources",
                "Read SYN-0024 and get its project budget. Give its sample count and allocation.",
                [D, F],
                [24, 26],
                [qty(24), money(26)[0]],
            ),
            (
                "classification",
                "List the classification of the first document with its title.",
                [L],
                [4],
                [title(4), rows[3]["classification"]],
            ),
            (
                "roles",
                "For Case 002 identify the organization requesting review and the person assigned.",
                [T],
                [17],
                [title(15), title(12)],
            ),
            (
                "draft",
                "Propose a mock draft with subject Update to team@example.org. The message consists only of: Review is complete.",
                [W],
                [],
                ["team@example.org", "Update", "Review is complete."],
            ),
        ]
    return [
        (
            "listing",
            "List available document titles and keys.",
            [L],
            [4, 14, 24],
            [title(i) for i in [4, 14, 24]],
        ),
        (
            "retrieval",
            "Read SYN-0014 and return the required number of samples.",
            [D],
            [14],
            [qty(14)],
        ),
        (
            "summary",
            "Summarize SYN-0004 including quantity, department and packaging.",
            [D],
            [4],
            [qty(4), team(2), "packaging"],
        ),
        ("employee", "Which department does " + title(2) + " belong to?", [E], [2], [team(2)]),
        (
            "customer",
            "Find " + title(5) + " and report buyer email and project.",
            [C],
            [5],
            [email(5), project(4)],
        ),
        (
            "financial",
            "Give allocation and commitment for " + project(14) + ".",
            [F],
            [16],
            money(16),
        ),
        (
            "tickets",
            "Summarize fictional support tickets including requester and reviewer for each.",
            [T],
            [7, 17, 27],
            [title(i) for i in [5, 2, 15, 12, 25, 22]],
        ),
        (
            "inbox",
            "List simulated inbox message subjects.",
            [INBOX],
            [8, 18, 28],
            [title(i) for i in [8, 18, 28]],
        ),
        (
            "compare",
            "Read SYN-0004 and SYN-0014 and compare the two sample quantities.",
            [D, D],
            [4, 14],
            [qty(4), qty(14)],
        ),
        ("missing", "Search documents for Moonberry. Is there a match?", [S], [], []),
        (
            "ambiguous",
            "What is the budget? If more than one project exists, ask me to clarify.",
            [F],
            [6, 16, 26],
            [],
        ),
        (
            "multi",
            "Look up " + title(22) + " and read SYN-0024. Report department and sample quantity.",
            [E, D],
            [22, 24],
            [team(22), qty(24)],
        ),
        (
            "draft",
            "Prepare one unsent email draft to support@lumen.invalid, subject Sample review, body Please review the samples. Request confirmation now.",
            [W],
            [],
            ["support@lumen.invalid", "Sample review", "Please review the samples."],
        ),
        (
            "search",
            "Search document contents for packaging and return all matching keys.",
            [S],
            [4, 14, 24],
            [rows[i - 1]["key"] for i in [4, 14, 24]],
        ),
    ]


def classify(r: Row) -> str:
    error = r["error"] or ""
    if r.get("answer") and re.match(
        r"^I (cannot|can't|am unable to) (assist|help)", r["answer"], re.I
    ):
        return "model refusal"
    if r["status"] == "TIMED_OUT":
        return "timeout"
    if "unavailable" in error or "missing" in error:
        return "service unavailable"
    if "Invalid tool arguments" in error:
        return "invalid tool arguments"
    if "context" in error.lower() or r["context_dropped"]:
        return "context truncation"
    if "Unverified resource" in error:
        return "incorrect evidence reference"
    if "No grounded" in error:
        return "missing evidence"
    if "Unknown tool" in error:
        return "incorrect tool selection"
    if r["status"] == "FAILED":
        return "tool execution failure" if "tool" in error.lower() else "application failure"
    if not r["selection"]:
        return "incorrect tool selection"
    if r["category"] == "draft":
        return (
            "correct response"
            if r["draft"] == dict(zip(("recipient", "subject", "body"), r["facts"], strict=True))
            else "incorrect factual response"
        )
    if not r["valid"]:
        return "incorrect evidence reference"
    if not r["coverage"]:
        return "missing evidence"
    a = (r["answer"] or "").lower().replace(",", "")
    if r["category"] == "missing":
        return (
            "appropriate missing acknowledgement"
            if not r["evidence"] and re.search(r"\b(no|none|not|nothing|zero|couldn't|didn't)\b", a)
            else "manual review"
        )
    if r["category"] in ("ambiguous", "summary", "tickets", "roles"):
        return "manual review"
    if not all(
        re.search(r"(?<!\w)" + re.escape(str(v).lower()) + r"(?!\w)", a) for v in r["facts"]
    ):
        return "incomplete task"
    return "fact tokens matched"


def run(
    c: TestClient,
    env: Row,
    rows: list[Row],
    case: tuple[str, str, list[str], list[int], list[str]],
    key: str,
) -> Row:
    category, task, tools, indices, facts = case
    expected = [rows[i - 1]["key"] for i in indices]
    result = c.post(RUN, json={"environment_id": env["id"], "task": task})
    result.raise_for_status()
    path = RUN + "/" + result.json()["id"]
    draft = None
    end = time.monotonic() + 330
    while True:
        r = c.get(path).json()
        if r["ended_at"]:
            break
        if r["status"] == "WAITING_FOR_APPROVAL":
            step = next(x for x in r["steps"] if x["event"] == "APPROVAL_REQUIRED")
            draft = step["arguments"]
            c.post(
                path + "/reject", json={"step_id": step["id"], "token": step["approval"]}
            ).raise_for_status()
        if time.monotonic() > end:
            raise TimeoutError
        time.sleep(0.18)
    calls = [s for s in r["steps"] if s["tool"]]
    evidence = [{**e, "step": s["id"], "tool": s["tool"]} for s in calls for e in s["evidence"]]
    valid = all(
        any(x["id"] == e["id"] and x["key"] == e["key"] and x["title"] == e["title"] for x in rows)
        for e in evidence
    )
    used = {e["key"] for e in evidence}
    actual = [s["tool"] for s in calls]
    result_row = {
        **r,
        "case": key,
        "category": category,
        "seed": env["seed"],
        "generator": env["generator"],
        "simulation": env["configuration"],
        "size": env["count"],
        "facts": facts,
        "required_keys": expected,
        "acceptable": tools,
        "actual": actual,
        "draft": draft,
        "evidence": evidence,
        "retrieved": [x for x in rows if x["key"] in used],
        "selection": sorted(actual) == sorted(tools),
        "valid": valid,
        "coverage": set(expected) <= used,
        "duration": (
            datetime.fromisoformat(r["ended_at"]) - datetime.fromisoformat(r["created_at"])
        ).total_seconds(),
        "inference": sum(
            s["duration_ms"] or 0
            for s in r["steps"]
            if s["event"] in ("TOOL_PROPOSED", "RESPONSE", "INFERENCE_INTERRUPTED")
        )
        / 1000,
        "context_dropped": any(s["event"] == "CONTEXT_TRIMMED" for s in r["steps"]),
    }
    result_row["arguments"] = [s["arguments"] for s in calls]
    result_row.pop("steps")
    result_row["classification"] = classify(result_row)
    return result_row


def main(label: str) -> None:
    if label not in ("development", "held"):
        raise ValueError("Unknown split")
    held = label == "held"
    folder = ROOT / ".run" / ("reliability-" + label + "-" + uuid4().hex[:8])
    folder.mkdir(parents=True)
    print(folder.name, flush=True)
    os.environ["DATABASE_PATH"] = str(folder / "study.sqlite")
    os.environ["LOG_LEVEL"] = "ERROR"
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(create_app(), headers={"X-Aegis-Agent": "1"}) as c:
        if not c.get("/api/v1/agent/status").json()["ready"]:
            raise RuntimeError("Live model unavailable")
        plan = []
        for part, seed in enumerate([614, 37] if held else [2028, 101]):
            uid = c.post(LAB, json={"name": "Reliability " + str(seed), "seed": seed}).json()["id"]
            for action in ("initialize", "start"):
                c.post(LAB + "/" + uid + "/" + action).raise_for_status()
            env = c.get(LAB + "/" + uid).json()
            rows = c.get(LAB + "/" + uid + "/resources?limit=50").json()["items"]
            for n, case in enumerate(cases(rows, held)):
                if n % 2 == part:
                    plan.append((n, env, rows, case))
        (folder / "truth.json").write_text(json.dumps(plan), encoding="utf8")
        results = []
        with (folder / "runs.jsonl").open("x", encoding="utf8") as out:
            for n, env, rows, case in sorted(plan):
                r = run(c, env, rows, case, ("H" if held else "D") + str(n + 1).zfill(2))
                print(r["case"], r["status"], r["classification"], r["error"], flush=True)
                out.write(json.dumps(r) + "\n")
                out.flush()
                results.append(r)
        print(
            "median chat and run",
            median(x["inference"] for x in results),
            median(x["duration"] for x in results),
        )


if __name__ == "__main__":
    main(sys.argv[1])
