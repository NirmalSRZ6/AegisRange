import asyncio
import json
import os
import stat
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from test_experiments import research as research

from app.endpoint import Command, Monitor, empty, merge
from app.fim import LIMIT, compare, directory, scan
from app.lab import Problem
from app.windows_events import demo, normalize


def test_only_metadata_and_cursor() -> None:
    state = empty()
    batch = demo("2026-01-01T12:00:00Z")
    state["channels"] = [x["channel"] for x in batch]
    for x in batch:
        for row in x["rows"]:
            row.update(command="private", message="private", user="private")
    merge(state, batch)
    assert "private" not in json.dumps(state)
    assert len(state["rows"]) == 7
    merge(state, batch)
    assert len(state["rows"]) == 7
    assert normalize("System", {}) is None
    assert normalize("Application", {**batch[0]["rows"][0], "provider": "other"}) is None
    for i in range(60):
        batch[0]["rows"][0]["record"] = i + 2
        state["retention"] = 50
        merge(state, batch)
    assert len(state["rows"]) == 50 and state["cursors"]["Application"] == 61
    merge(
        state,
        [
            dict(channel="Security", state="ACCESS DENIED", rows=[]),
            dict(channel="System", state="UNAVAILABLE", rows=[]),
        ],
    )
    assert (
        state["health"]["Security"] == "ACCESS DENIED"
        and state["health"]["System"] == "UNAVAILABLE"
    )


def test_lifecycle(tmp_path: Path) -> None:
    async def run() -> None:
        monitor = Monitor(tmp_path)
        demo_cmd = Command(mode="demo", action="start")
        with patch("app.endpoint.read_windows", side_effect=AssertionError) as windows:
            assert (await monitor.command(Command(mode="demo", action="status")))[
                "active"
            ] == "disabled"
            assert not (tmp_path / ".endpoint-local").exists()
            with pytest.raises(Problem):
                await monitor.command(Command(mode="local", action="start", confirm=True))
            assert (await monitor.command(demo_cmd))["count"] == 7
            await monitor.command(Command(mode="demo", action="stop"))
            assert (await Monitor(tmp_path).command(demo_cmd))["count"] == 7
            with pytest.raises(Problem):
                await monitor.command(Command(mode="demo", action="clear"))
            assert not (tmp_path / ".endpoint-local/local.sqlite").exists()
            windows.assert_not_called()

    asyncio.run(run())


def test_cursor_recovery_and_stop(tmp_path: Path) -> None:
    async def run() -> None:
        m = Monitor(tmp_path)
        state = empty()
        state.update(channels=["Application"], cursors={"Application": 4})
        m.storage("local", state)
        other = Monitor(tmp_path)
        assert other.storage("demo")["rows"] == []
        assert other.storage("local")["cursors"] == {"Application": 4}
        waiting = asyncio.Event()

        async def fake(cursors: dict[str, int], channels: list[str]) -> list[dict[str, object]]:
            assert cursors == {"Application": 4} and channels == ["Application"]
            waiting.set()
            await asyncio.sleep(100)
            return []

        with patch("app.endpoint.read_windows", side_effect=fake):
            m.active = "local"
            import time

            m.started = time.monotonic()
            m.job = asyncio.create_task(m.poll("local", 0))
            await asyncio.wait_for(waiting.wait(), 2)
            await m.close()
            assert m.active is None and m.job is None and m.storage("local") == state

    asyncio.run(run())


def test_file_boundaries(tmp_path: Path) -> None:
    p = directory(tmp_path, ".integrity-lab", True)
    file = p / "rules.txt"
    file.write_bytes(b"test specimen")
    before = scan(tmp_path, ["rules.txt"])
    assert "test specimen" not in str(before)
    with pytest.raises(Problem):
        scan(tmp_path, ["../rules.txt"])
    with pytest.raises(Problem):
        directory(tmp_path, "..", False)
    with file.open("ab") as stream:
        stream.write(b" more")
    (p / "signal.txt").write_bytes(b"new")
    after = scan(tmp_path, ["rules.txt", "signal.txt"])
    assert compare(before, after) == {"rules.txt": "Modified", "signal.txt": "Added"}
    assert compare(after, before)["signal.txt"] == "Missing"
    (p / "sample.json").write_bytes(b"a" * (LIMIT + 1))
    with pytest.raises(Problem):
        scan(tmp_path, ["sample.json"])
    os.link(file, tmp_path / "alias.txt")
    with pytest.raises(Problem):
        scan(tmp_path, ["rules.txt"])

    class Reparse:
        st_mode = stat.S_IFDIR
        st_file_attributes = stat.FILE_ATTRIBUTE_REPARSE_POINT

    with patch.object(Path, "lstat", return_value=Reparse()):
        with pytest.raises(Problem):
            directory(tmp_path, ".integrity-lab", False)
    with patch.object(Path, "lstat", return_value=os.stat_result((stat.S_IFLNK,) * 10)):
        with pytest.raises(Problem):
            directory(tmp_path, ".integrity-lab", False)


def test_baseline_explicit(tmp_path: Path) -> None:
    async def run() -> None:
        m = Monitor(tmp_path)
        await m.command(Command(mode="demo", action="register"))
        specimen = tmp_path / ".integrity-lab/signal.txt"
        specimen.write_bytes(b"baseline")
        await m.command(Command(mode="demo", action="baseline"))
        with specimen.open("ab") as f:
            f.write(b" added")
        with pytest.raises(Problem):
            await m.command(Command(mode="demo", action="replace"))
        result = await m.command(Command(mode="demo", action="verify"))
        assert result["changes"]["signal.txt"] == "Modified"
        updated = await m.command(Command(mode="demo", action="replace", confirm=True))
        assert updated["changes"]["signal.txt"] == "Unchanged"
        assert specimen.read_bytes() == b"baseline added"

    asyncio.run(run())


def test_browser_gate(research: TestClient) -> None:
    path = "/api/v1/endpoint"
    cmd = dict(action="start", mode="local", confirm=True)
    assert research.post(path, json=cmd).status_code == 403
    assert (
        research.post(path, json=cmd, headers={"origin": "https://invalid.invalid"}).status_code
        == 403
    )
    assert research.get(path).status_code == 405
    assert research.post(path, json={**cmd, "path": "outside"}).status_code == 422
