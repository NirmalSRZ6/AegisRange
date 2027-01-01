"""Standalone, single-use live studies. Only generated incidents and installed local Ollama."""

import json
import os
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def prepare() -> None:
    target = Path("../.run", f"cases13-{uuid4().hex[:6]}").resolve()
    target.mkdir(parents=True)
    print(target.name, flush=True)
    os.environ["DATABASE_PATH"] = str(target / "study.sqlite")
    command.upgrade(Config("alembic.ini"), "head")
    with (
        TestClient(
            create_app(Settings(log_level="ERROR", shield=None, ollama_enabled=False)),
            headers={"X-Aegis-Agent": "1"},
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

        for n in range(1, 26):
            eid = api(
                "experiments",
                dict(
                    mode="fixture",
                    scenario=f"SCN-{n:03}",
                    seed=913000 + n,
                ),
            )["id"]
            path = "experiments/" + eid
            api(path + "/start", {})
            assert finish(path)["status"] == "COMPLETED"
            case = api("evidence", dict(kind="experiment", key=eid))["id"]
            path = "evidence/" + case
            assert api(path + "/verify", {})["status"] == "VERIFIED"
            rows = api(path + "/view", {})["items"]

            print(json.dumps(dict(scenario=n, collection=case, items=rows)), file=log, flush=True)
            print(
                n,
                *[
                    tuple(
                        x["data"].get(k)
                        for k in (
                            "decision",
                            "reason",
                            "outcome",
                            "level",
                            "key",
                            "detector",
                            "status",
                            "rules",
                        )
                        if x["data"].get(k)
                    )
                    for x in rows
                    if x["kind"] in ("operation", "alert_record", "finding")
                ],
                flush=True,
            )


if __name__ == "__main__":
    prepare()
