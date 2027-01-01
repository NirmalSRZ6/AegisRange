"""Run with pytest -s tests/test_reproduction.py for the local observations."""

import tracemalloc
from pathlib import Path
from time import perf_counter

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import lab
from app.config import Settings
from app.db import database_engine, ready
from app.main import create_app
from app.synthetic import Limits, digest, generate


def test_reproduction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "demo.sqlite"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    settings = Settings(sim_limits=Limits())
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "0001")
    engine = database_engine(path)
    assert not ready(engine)
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")
    assert ready(engine)

    def storage() -> int:
        with engine.connect() as conn:
            return int(conn.scalar(text("PRAGMA page_count"))) * int(
                conn.scalar(text("PRAGMA page_size"))
            )

    start = storage()
    base = "/api/v1/simulations"
    with TestClient(create_app(settings)) as c:

        def build(seed: int, size: str) -> str:
            r = c.post(base, json={"name": f"Study {seed}", "seed": seed, "size": size})
            assert r.status_code == 201
            url = base + "/" + r.json()["id"]
            before = perf_counter()
            response = c.post(url + "/initialize")
            ms = 1000 * (perf_counter() - before)
            assert response.status_code == 200
            value = response.json()
            print(size, seed, value["id"], value["count"], value["digest"], round(ms, 3), "ms API")
            assert value["count"] == (30 if size == "SMALL" else 120)
            return str(url)

        a, b, d = build(2028, "SMALL"), build(2028, "SMALL"), build(2029, "SMALL")
        assert a != b

        def content(url: str) -> list[dict[str, object]]:
            rows = c.get(url + "/resources?limit=50").json()["items"]
            return [
                {k: v for k, v in row.items() if k not in ("id", "environment_id")} for row in rows
            ]

        original = content(a)
        assert original == content(b)
        changed = sum(x != y for x, y in zip(original, content(d), strict=True))
        assert changed and original[5] != content(d)[5]
        print("Changed records", changed)
        initial = c.get(a).json()["digest"]
        assert initial == c.get(b).json()["digest"] != c.get(d).json()["digest"]
        before = perf_counter()
        result = c.post(a + "/snapshots")
        print("Snapshot API ms", round((perf_counter() - before) * 1000, 3))
        assert result.status_code == 201
        sid = c.get(a + "/snapshots").json()["items"][0]["id"]
        with Session(engine) as db, db.begin():
            env = lab.owner(db, a.split("/")[-1])
            data = lab.current(db, env)
            data.records[0].content = "Demo-only synthetic update"
            lab.replace(db, env, data, data.encode(30, settings.sim_limits))
            print("Edited digest", env.digest)
            assert env.digest != initial
        before = perf_counter()
        restored = c.post(a + f"/snapshots/{sid}/restore")
        print("Restore API ms", round((perf_counter() - before) * 1000, 3))
        assert restored.json()["digest"] == initial and content(a) == original
        rid = c.get(a + "/resources").json()["items"][0]["id"]
        states = [c.get(x).json() for x in (a, b)]
        outcomes = [
            c.get(b + "/resources/" + rid).status_code,
            c.post(b + f"/snapshots/{sid}/restore").status_code,
            c.post(a + "/stop").status_code,
        ]
        assert outcomes == [404, 404, 409]
        assert states == [c.get(x).json() for x in (a, b)] and original == content(a) == content(b)
        print("Rejections", outcomes)
        build(2028, "MEDIUM")
        print("SQLite logical bytes", start, storage(), storage() - start)
    engine.dispose()
    for n in [30, 120]:
        t = perf_counter()
        obj = generate(2028, n)
        print("Generate", n, "ms", round((perf_counter() - t) * 1000, 3))
        assert digest(obj.encode(n, settings.sim_limits))
        tracemalloc.start()
        try:
            generate(2028, n).encode(n, settings.sim_limits)
            print("Peak traced bytes", n, tracemalloc.get_traced_memory()[1])
        finally:
            tracemalloc.stop()
