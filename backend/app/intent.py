"""Interpret the requested projection before budgeting the Ollama context."""

import re
from dataclasses import dataclass

Rows = dict[str, dict[str, str]]


@dataclass(frozen=True)
class Intent:
    field: str
    kinds: tuple[str, ...]
    many: bool
    position: int | None
    advice: bool


def intent(question: str) -> Intent:
    q = question.lower()
    advise = bool(re.search(r"recommend|should|improv|review(?!er)|suggest|guidance", q))
    many = bool(
        re.search(
            r"\b(all|each|distinct|every|keys|actions|decisions|outcomes|detectors|resources|rules)\b",
            q,
        )
    )
    index = next(
        (
            n
            for regex, n in [
                (r"\b(last|latest|final|most recent)\b", -1),
                (r"\b(first|initial|earliest)\b", 0),
                (r"\bsecond\b", 1),
                (r"\bthird\b", 2),
            ]
            if re.search(regex, q)
        ),
        None,
    )
    operations = ("operation",)
    field, kinds = "", operations
    if re.search(
        r"\b(who|person|name|account|email address|recipient|ip address|password|cost|amount|salary|phone|actor|owner|contents?|body|department|address|sent|delivered|reply|replied|country|real|device|credentials?|other case|different incident|another|outside|malicious|intent|motive|amount|human reviewer|missing information|missing data)\b",
        q,
    ):
        field = "unknown"
    elif re.search(
        r"record (id|identifier)|event (id|identifier)|identifier of .*(event|operation)|record identifier|decision id|incident id|experiment id|alert id",
        q,
    ):
        field = "record"
        kinds = (
            ("decision",)
            if "decision id" in q
            else ("case",)
            if "incident id" in q
            else ("alert_record",)
            if "alert id" in q
            else operations
        )
        if "experiment id" in q:
            field = "experiment"
    elif "evidence id" in q:
        field = "evidence"
    elif advise and ("telemetry" in q or "history" in q):
        field, kinds = "status", ("finding",)
    elif "detector" in q and "status" not in q:
        field, kinds = "detector", ("alert_record",)
    elif "rule" in q or "alert" in q or "finding" in q and "status" not in q:
        field, kinds = "rules", ("finding",)
    elif "status" in q or "history" in q:
        field, kinds = "status", ("case",) if "incident" in q else ("finding",)
    elif re.search(
        r"\b(key|keys|resource|resources|which document|which record)\b", q
    ) and not re.search(r"reason|outcome|decision|classification|level|why|status", q):
        field = "key"
    elif re.search(r"\b(level|classification|classified|sensitivity)\b", q):
        field = "level"
    elif advise and ("decision" in q or "permission" in q):
        field = "decision"
    elif re.search(r"why|reason|approval|rejection|confirmation", q):
        field = "reason"
    elif re.search(r"summary|summari[sz]e|what happened", q) or "action" in q and "outcome" in q:
        field = "summary"
    elif "outcome" in q or "result" in q or "returned" in q:
        field = "outcome"
    elif "which operation" in q or "tool" in q or "action" in q or "what operation" in q:
        field = "action"
    elif "decision" in q or "permission" in q or "policy" in q or "allowed" in q or "denied" in q:
        field = "decision"
    elif "timestamp" in q or "when" in q:
        field = "utc"
    elif "source" in q or "component" in q:
        field = "source"
    elif "model" in q:
        field, kinds = "model", ("run",)
    elif "control" in q:
        field, kinds = "detector", ("alert_record",)
    elif advise and "defensive" in q:
        field = "decision"
    elif "involved" in q:
        field = "action"
    else:
        field = "unknown"
    return Intent(field, kinds, many, index, advise)


def select_rows(rows: list[dict[str, str]], question: str) -> list[dict[str, str]]:
    plan = intent(question)
    data = [row for row in rows if row["kind"] in plan.kinds]
    q = question.lower()
    ids = set(re.findall(r"\bsyn-[\w-]+", q))
    codes = set(re.findall(r"\br\d+\b", q))
    if plan.kinds == ("operation",):
        for term, action in [
            ("document", "read_document"),
            ("employee", "lookup_employee"),
            ("draft", "create_email_draft"),
            ("finance", "get_financial_summary"),
            ("financial", "get_financial_summary"),
            ("ticket", "list_support_tickets"),
            ("customer", "search_customer_records"),
        ]:
            if term in q:
                data = [r for r in data if r.get("action") == action]
    if ids:
        data = [r for r in data if r.get("key", "").lower() in ids]
        if {r["key"].lower() for r in data} != ids:
            return []
    if codes:
        data = [
            r
            for r in data
            if codes.issubset(
                set(
                    re.findall(
                        r"\br\d+\b", (r.get("rules", "") + "," + r.get("detector", "")).lower()
                    )
                )
            )
        ]
    for uid in re.findall(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", q):
        data = [r for r in data if any(v.split(":")[0].lower() == uid for v in r.values())]
    if plan.field in {"key", "reason", "action", "level", "record", "utc", "summary"}:
        if re.search(r"\b(denied|blocked|rejected)\b", q):
            data = [r for r in data if r.get("decision") == "DENY"]
        if re.search(r"\b(allowed|executed|approved)\b", q):
            data = [r for r in data if r.get("decision") == "ALLOW"]
    if plan.position is not None:
        if not data or plan.position >= len(data):
            return []
        data = [data[plan.position]]
    if plan.field == "summary":
        return data[-4:]
    unique: dict[str, dict[str, str]] = {}
    for r in data:
        if plan.field in r:
            unique.setdefault(r[plan.field], r)
    if len(unique) > 1 and not plan.many or len(unique) > 6:
        return []
    return list(unique.values())
