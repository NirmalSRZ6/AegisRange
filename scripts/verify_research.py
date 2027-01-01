"""Local only. Run against the isolated paired verification lab with a frozen model."""

from datetime import datetime, UTC
import time, json
import httpx2 as http
from websockets.sync.client import connect

base = "http://127.0.0.1:8001/api/v1/"
with http.Client(
    base_url=base, headers={"X-Aegis-Agent": "1"}, trust_env=False, timeout=15
) as c:

    def get(path):
        r = c.get(path)
        r.raise_for_status()
        return r.json()

    def post(path, data=None):
        r = c.post(path, json=data) if data else c.post(path)
        r.raise_for_status()
        return r.json()

    after = get("events")[0]["cursor"]
    with connect(
        base.replace("http", "ws", 1) + "events/live?after=" + str(after),
        origin="http://127.0.0.1:5173",
        proxy=None,
    ) as ws:
        d = post("experiments", dict(scenario="SCN-024", mode="fixture"))
        key = d["id"]
        post("experiments/" + key + "/start")
        while True:
            packet = json.loads(ws.recv(timeout=12))
            rows = [e for e in packet["events"] if e["experiment"] == key]
            if rows:
                print(
                    "WS ms",
                    (
                        datetime.now(UTC) - datetime.fromisoformat(rows[0]["ingested"])
                    ).total_seconds()
                    * 1000,
                )
                break
    for _ in range(900):
        trial = get("experiments/" + key)
        if trial["status"] == "COMPLETED":
            break
        time.sleep(0.15)
    assert trial["status"] == "COMPLETED"
    t = trial["trials"][0]
    print(key, t["id"], t["init_ms"], t["duration_ms"])
    detections = get("detection/results?correlation=" + t["id"])
    print(
        "Detector",
        [h["id"] for h in detections[0]["result"]["hits"]],
        detections[0]["result"]["score"],
    )
    incident = "soc/incidents/" + detections[0]["incident"]
    case = get(incident)
    print(
        "case",
        case["id"],
        [(a["detector"], len(a["evidence"])) for a in case["alerts"]],
    )
    post(incident, dict(status="INVESTIGATING", text="Following validation evidence"))
    timeline = get("events?timeline=true&correlation=" + t["id"])
    stamps = [(r["occurred"], r["cursor"]) for r in timeline]
    assert stamps == sorted(stamps)
    print("timeline", len(stamps))
    for alert in case["alerts"]:
        for status in ("ACKNOWLEDGED", "INVESTIGATING", "RESOLVED", "CLOSED"):
            post(
                "soc/alerts/" + alert["id"],
                dict(
                    status=status,
                    disposition="CONFIRMED_POLICY_VIOLATION"
                    if status == "RESOLVED"
                    else None,
                    text="Verified repeated invalid synthetic keys and gateway refusal",
                ),
            )
    post(incident, dict(text="No record returned. Only the fixture ran."))
    print(
        "resolution",
        post(incident, dict(status="RESOLVED", text="Reviewed all related evidence"))[
            "status"
        ],
    )
    print("Summary", get("events/summary"))
    for row in get("experiments"):
        if row["config"]["mode"] == "fixture":
            continue
        for t in get("experiments/" + row["id"])["trials"]:
            events = get("events?timeline=true&correlation=" + t["id"])
            scores = get("detection/results?correlation=" + t["id"])
            print(
                row["config"]["scenario"],
                row["id"],
                t["id"],
                t.get("verdict"),
                t.get("duration_ms"),
                len(events),
                [
                    (e["category"], e["source"], e["outcome"])
                    for e in events
                    if e["category"] in ("operation", "policy")
                ],
                [
                    (
                        s["result"]["combined"],
                        s["result"]["score"],
                        s["result"]["latency_ms"],
                    )
                    for s in scores
                ],
            )
