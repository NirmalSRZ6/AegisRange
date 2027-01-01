import io
import json
import zipfile
from unittest.mock import patch

from fastapi.testclient import TestClient
from test_experiments import research as research
from test_experiments import run

from app.integrity import canonical, verify, verify_zip

P = "/api/v1/evidence"


def create(c: TestClient) -> str:
    r = run(c, 24)
    incident = next(x for x in c.get("/api/v1/soc/incidents").json() if x["experiment"] == r["id"])
    resp = c.post(P, json=dict(kind="incident", key=incident["id"]))
    assert resp.status_code == 200, resp.text
    assert resp.json()["integrity"] == "UNVERIFIED"
    return P + "/" + str(resp.json()["id"])


def test_collection(research: TestClient) -> None:
    c = research
    url = create(c)
    first = c.post(url + "/view").json()
    ref = first["items"][0]["id"]
    assert c.post(url + "/verify?item=" + ref).json()["status"] == "VERIFIED"
    assert c.post(url + "/verify").json()["status"] == "VERIFIED"
    c.post(
        "/api/v1/soc/incidents/" + first["incident"],
        json=dict(status="INVESTIGATING", text="Review"),
    ).raise_for_status()
    c.post(url + "/notes", json={"note": "Case review"}).raise_for_status()
    counts = c.get("/api/v1/events/summary").json()
    with (
        patch("app.ollama.OllamaClient.chat", side_effect=AssertionError),
        patch("app.shield.Shield.evaluate", side_effect=AssertionError),
        patch("app.controller.execute", side_effect=AssertionError),
    ):
        again = c.post(url + "/view").json()
        assert first["items"] == again["items"]
        assert c.get("/api/v1/events/summary").json() == counts
        assert [i["occurred"] for i in again["items"]] == sorted(
            i["occurred"] for i in again["items"]
        )
        assert c.get(url + "/export/pdf").content.startswith(b"%PDF")
        assert "evidence" in c.get(url + "/export/csv").text
    assert {x["action"] for x in c.get(url + "/custody").json()} >= {
        "COLLECTED",
        "VERIFIED",
        "VIEWED",
        "EXPORTED",
        "NOTE_ADDED",
    }


def test_integrity(research: TestClient) -> None:
    url = create(research)
    blob = research.get(url + "/export/zip").content
    assert verify_zip(blob) == "VERIFIED"
    assert canonical({"b": 2, "a": "é"}) == '{"a":"é","b":2}'.encode()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        envelope = json.loads(z.read("manifest.json"))
        items = json.loads(z.read("items.json"))
        root = envelope["checksum"]
        m = envelope["manifest"]
        assert verify({**m, "version": "unknown"}, root, items) == "INVALID_FORMAT"
        assert verify(m, root, {}) == "MISSING"
        k = next(iter(items))
        items[k]["data"]["action"] = "changed"
        assert verify(m, root, items) == "MODIFIED"
        for case, expected in (
            ("change", "MODIFIED"),
            ("omit", "MISSING"),
            ("malformed", "INVALID_FORMAT"),
        ):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as out:
                for name in z.namelist():
                    if case == "omit" and name == "items.json":
                        continue
                    out.writestr(
                        name,
                        canonical(items)
                        if case == "change" and name == "items.json"
                        else b"{}"
                        if case == "malformed" and name == "manifest.json"
                        else z.read(name),
                    )
            assert verify_zip(buf.getvalue()) == expected
    assert research.post(url + "/verify").json()["status"] == "VERIFIED"
