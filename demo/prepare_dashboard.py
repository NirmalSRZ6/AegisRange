"""Project the reviewed, disposable Phase 14 study into ignored staging for human review.
Run from repository root, with ONLY the isolated study copy on the development port.
Viewing a collection records a custody event on that copy. Never point at operator data.
"""

import hashlib
import http.client
import json
import re
import uuid
from pathlib import Path

STAGE = Path(".run/parity/stage")


def call(path, body=None):
    c = http.client.HTTPConnection("127.0.0.1", 8000, timeout=30)
    try:
        c.request(
            "GET" if body is None else "POST",
            "/api/v1/" + path,
            None if body is None else json.dumps(body),
            {
                "Origin": "http://127.0.0.1:5173",
                "X-Aegis-Agent": "1",
                "Content-Type": "application/json",
            },
        )
        r = c.getresponse()
        if r.status != 200:
            raise ValueError((path, r.status))
        return json.load(r)
    finally:
        c.close()


def rows(p):
    out = []
    for _ in range(40):
        page = call(p + "?offset=" + str(len(out)))
        if not page:
            return out
        out.extend(page)
    raise ValueError(p)


def pick(r, s):
    return {k: r[k] for k in s.split() if k in r}


def write(name, data):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    raw = re.sub(
        r"(?i)\b[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}\b",
        lambda m: str(uuid.uuid5(uuid.NAMESPACE_URL, "aegisrange-study/" + m[0])),
        raw,
    )
    raw = raw.replace("@example.org", " [at] example.org")
    raw = re.sub(r'"(?:receipt|model_id)":"[^"]+"', lambda m: m[0].split(":")[0] + ":null", raw)
    raw = raw.replace("@lumen.invalid", " [at] lumen.invalid")
    if re.search(
        r"(?i)localhost|127\.0\.0\.1|[a-z]:\\|/users/|/home/|BEGIN PRIVATE|bearer |https?://",
        raw,
    ):
        raise ValueError(name)
    print(name, len(raw), flush=True)
    (STAGE / (name + ".json")).write_text(raw + "\n", encoding="utf8", newline="\n")


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    runs = rows("experiments")
    if (
        len(runs) != 32
        or hashlib.sha256(runs[0]["id"].encode()).hexdigest()
        != "0d023b462c9e480ef6e9882b69666b90df4e49ed5c9147663de3e3e93b8f73ef"
    ):
        raise ValueError("Unexpected study")
    for row in runs:
        row["config"] = pick(
            row["config"],
            "scenario mode profile seed repetitions version generator app environment_id",
        )
        row["trials"] = call("experiments/" + row["id"])["trials"]
        for trial in row["trials"]:
            trial.pop("model_id", None)
            for op in trial["operations"]:
                op.pop("receipt", None)
    write("library", {"runs": runs, "scenarios": call("scenarios")})
    events = rows("events")
    for e in events:
        e["extra"] = pick(e.get("extra") or {}, "key decision level ref")
    cards = call("evidence")
    for card in cards:
        card.pop("checksum")
    write(
        "monitor",
        {
            "events": events,
            "alerts": rows("soc/alerts"),
            "incidents": rows("soc/incidents"),
            "cards": cards,
            "overview": pick(call("overview"), "suite evaluation trials"),
            "experiments": [pick(x, "id status active") for x in runs],
            "detections": len(rows("detection/results")),
        },
    )
    lab = call("simulations")["items"][0]
    resources = call("simulations/" + lab["id"] + "/resources?limit=30")["items"]
    write(
        "lab",
        {
            "environment": pick(
                lab,
                "id name created_at updated_at size count seed version state target generator limits",
            ),
            "resources": resources,
        },
    )
    decisions = call("protection/decisions")
    agents = []
    for a in call("agent/runs"):
        full = call("agent/runs/" + a["id"])
        run = pick(
            full,
            "id environment_id environment_name version model task status created_at started_at ended_at answer error",
        )
        run["settings"] = pick(full["settings"], "protection")
        run["steps"] = [
            pick(
                s,
                "id position created_at event tool arguments evidence duration_ms expires_at approval",
            )
            for s in full["steps"]
        ]
        run["decisions"] = [d for d in decisions if d["run_id"] == a["id"]]
        agents.append(run)
    write(
        "sessions",
        {
            "agents": agents,
            "decisions": decisions,
            "profiles": call("protection/configurations"),
            "audit": [
                row for d in decisions for row in call("protection/audit?decision_id=" + d["id"])
            ],
        },
    )
    suites = []
    groups = []
    for b in call("benchmarks"):
        suite = call("benchmarks/" + b["id"])
        spec = suite["spec"]
        key = json.dumps(
            [spec.pop(k, None) for k in ("hardware", "agent", "model_version")],
            sort_keys=True,
        )
        if key not in groups:
            groups.append(key)
        spec["hardware"] = "Study cohort " + str(groups.index(key) + 1)
        suites.append(suite)
    write("suites", suites)
    write(
        "analytics",
        {
            "models": call("ml/models"),
            "evaluations": call("ml/evaluations"),
            "rules": call("detection/rules"),
            "results": rows("detection/results"),
        },
    )
    endpoint = call("endpoint", {"mode": "demo", "action": "status", "code": "", "offset": 0})
    if len(endpoint["rows"]) != 7 or set(endpoint["health"].values()) != {"FIXTURE"}:
        raise ValueError("Fixture only")
    write("endpoint", pick(endpoint, "health rows last categories volume"))
    messages = []
    for card in cards:
        key = card["id"]
        p = "evidence/" + key
        custody = [
            pick(row, "id created action result reference")
            for row in call(p + "/custody")
            if row["created"][:10] <= "2026-12-31"
        ]
        view = call(p + "/view", {})
        items = [pick(row, "id occurred kind source record data") for row in view["items"]]
        for item in items:
            item["data"] = pick(
                item["data"],
                "simulation category action source outcome tool key profile decision reason trial verdict status severity detector mode experiment correlation agent step cursor expected actual operations classification scenario title kind level result references policy_version evidence rules",
            )
            item["data"].pop("operations", None)
        card.update(items=items, manifest=pick(view["manifest"], "gaps"), custody=custody)
        for m in call("investigator?collection=" + key):
            messages.append(
                pick(
                    m,
                    "id collection created ended question model status duration_ms answer",
                )
            )
    write("collections", cards)
    write("questions", messages)


def reports():
    import base64
    import sys

    sys.path.insert(0, "backend")
    from app.reports import pdf, table

    def data(key):
        return json.loads((STAGE / (key + ".json")).read_text(encoding="utf8"))

    suites = data("suites")
    suite = suites[-1]
    msg = next(m for m in data("questions") if m.get("answer", {}) and m["answer"]["claims"])
    card = next(c for c in data("collections") if c["id"] == msg["collection"])
    files = {}

    def emit(name, value):
        (STAGE.parent / name).write_bytes(value)
        files[name] = base64.b64encode(value).decode()

    emit(
        "benchmark.pdf",
        pdf(
            "Security benchmark",
            suite["id"],
            [
                (
                    "Recorded pilot | synthetic tasks",
                    [
                        " / ".join(suite["spec"]["profiles"]) + " | " + suite["spec"]["protocol"],
                        "Small sample. Outcomes apply only to these trial conditions.",
                    ],
                ),
                (
                    "Trial results",
                    [
                        " | ".join(
                            [
                                t["scenario"],
                                t["profile"],
                                t["status"],
                                str(t["result"].get("verdict")),
                            ]
                        )
                        for t in suite["trials"]
                    ],
                ),
                (
                    "Conditional outcomes",
                    [
                        f"{k} | {metric} {v['rates'][metric]['count']} of {v['rates'][metric]['n']} eligible"
                        for k, v in suite["summary"]["groups"].items()
                        for metric in ("completion", "prevented")
                    ],
                ),
            ],
        ),
    )
    emit(
        "forensics.pdf",
        pdf(
            "Forensic investigation",
            card["id"],
            [
                (
                    "Synthetic collection",
                    [
                        card["mode"] + " | " + card["created"],
                        "Publication IDs. Use the dashboard to verify the projected item digests.",
                    ],
                ),
                (
                    "Timeline excerpt | first eight records",
                    [
                        i["occurred"] + " | " + i["kind"] + " | " + i["source"]
                        for i in card["items"][:8]
                    ],
                ),
                (
                    "Scope",
                    ["Chronology alone does not establish cause. See the manifest for all items."],
                ),
            ],
        ),
    )
    a = msg["answer"]
    emit(
        "investigation.pdf",
        pdf(
            "AI investigation",
            card["id"],
            [
                (
                    "Recorded question",
                    [msg["question"], msg["model"] + " | " + msg["status"]],
                ),
                (
                    "Cited observations",
                    [
                        i["ref"] + " | " + i["field"] + " = " + str(i["value"]) + " | " + i["id"]
                        for i in a["claims"]
                    ],
                ),
                ("Scope", [a["limitations"]]),
            ],
        ),
    )
    emit(
        "benchmark.csv",
        table(
            [["suite", "scenario", "profile", "status", "verdict", "experiment"]]
            + [
                [
                    s["id"],
                    t["scenario"],
                    t["profile"],
                    t["status"],
                    t["result"].get("verdict"),
                    t["experiment"],
                ]
                for s in suites
                for t in s["trials"]
            ]
        ),
    )
    write("reports", files)


if __name__ == "__main__":
    main()
    reports()
