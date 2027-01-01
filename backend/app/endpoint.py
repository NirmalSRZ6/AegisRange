"""Explicit, bounded endpoint sessions with storage outside the research engine."""

import asyncio
import os
import secrets
import time
from collections import Counter
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import Field, SecretStr
from sqlalchemy import JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.agent_tools import Strict
from app.db import database_engine
from app.fim import FILES, compare, directory, link, scan
from app.lab import Problem
from app.schema_v2 import now
from app.windows_events import CHANNELS, demo, normalize, read_windows

Mode = Literal["demo", "local"]


class Command(Strict):
    mode: Mode
    action: Literal[
        "status", "start", "stop", "clear", "register", "baseline", "verify", "replace", "retention"
    ]
    code: SecretStr | None = None
    confirm: bool = False
    retention: int = Field(default=200, ge=50, le=500)
    interval: int = Field(default=60, ge=30, le=300)
    offset: int = Field(default=0, ge=0, le=500)
    channels: list[str] = Field(default_factory=lambda: ["Application", "System"], max_length=4)
    files: list[str] = Field(default_factory=lambda: list(FILES), max_length=3)
    watch: bool = False


class Base(DeclarativeBase):
    pass


class Snapshot(Base):
    __tablename__ = "monitor_v1"
    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[dict[str, Any]] = mapped_column(JSON)


def empty() -> dict[str, Any]:
    return dict(
        rows=[],
        cursors={},
        health={},
        last=None,
        retention=200,
        interval=60,
        baseline=None,
        checked=None,
        changes={},
        files=[],
        watch=False,
        channels=[],
        error=None,
    )


def merge(state: dict[str, Any], batch: list[dict[str, Any]]) -> None:
    for group in batch:
        channel = group["channel"]
        if channel not in CHANNELS or channel not in state["channels"]:
            continue
        health = group["state"]
        state["health"][channel] = (
            health if health in ("AVAILABLE", "ACCESS DENIED", "FIXTURE") else "UNAVAILABLE"
        )
        if health not in ("AVAILABLE", "FIXTURE"):
            continue
        original = state["cursors"].get(channel, 0)
        for row in sorted(
            group["rows"][:40], key=lambda x: x.get("record") if type(x.get("record")) is int else 0
        ):
            meta = normalize(channel, row)
            if meta is None or meta.record <= state["cursors"].get(channel, 0):
                continue
            state["rows"].append(meta.model_dump())
            state["cursors"][channel] = meta.record
        if original == 0:
            state["cursors"].setdefault(channel, 0)
        state["last"] = now()
    state["rows"] = sorted(state["rows"], key=lambda x: x["utc"], reverse=True)[
        : state["retention"]
    ]


class Monitor:
    def __init__(self, root: Path, code: str = ""):
        self.root = root
        self.code = code
        self.active: Mode | None = None
        self.job: asyncio.Task[None] | None = None
        self.lock = asyncio.Lock()
        self.generation = 0
        self.started = 0.0
        self.busy = False
        self.failure: str | None = None

    def storage(self, mode: Mode, save: dict[str, Any] | None = None) -> dict[str, Any]:
        if save is None and not (self.root / ".endpoint-local").exists():
            return empty()
        folder = directory(self.root, ".endpoint-local", save is not None)
        p = folder / (mode + ".sqlite")
        for suffix in ("", "-journal", "-wal", "-shm"):
            f = folder / (p.name + suffix)
            try:
                s = f.lstat()
            except FileNotFoundError:
                continue
            if link(s) or s.st_nlink != 1:
                raise Problem("Unsafe storage path")
        if save is None and not p.exists():
            return empty()
        engine = database_engine(p)
        try:
            if save is not None:
                Base.metadata.create_all(engine)
            with Session(engine) as db, db.begin():
                if save is not None:
                    db.merge(Snapshot(id=1, data=save))
                    return save
                row = db.get(Snapshot, 1)
                return row.data if row else empty()
        finally:
            engine.dispose()

    def verify(self, state: dict[str, Any]) -> None:
        if state["baseline"] is None:
            raise Problem("Create a baseline first")
        state["current"] = scan(self.root, state["files"])
        state["changes"] = compare(state["baseline"], state["current"])
        state["checked"] = now()

    async def poll(self, mode: Mode, epoch: int) -> None:
        try:
            while self.active == mode and self.generation == epoch:
                if time.monotonic() - self.started >= 3600:
                    break
                state = self.storage(mode)
                self.busy = True
                try:
                    batch = await asyncio.wait_for(
                        read_windows(state["cursors"], state["channels"]), 15
                    )
                except (TimeoutError, ValueError, OSError):
                    batch = [
                        dict(channel=c, state="UNAVAILABLE", rows=[]) for c in state["channels"]
                    ]
                async with self.lock:
                    if self.generation != epoch:
                        return
                    state = self.storage(mode)
                    merge(state, batch)
                    self.storage(mode, state)
                    self.busy = False
                await asyncio.sleep(state["interval"])
        except Exception:
            self.failure = "Collection interrupted"
        finally:
            if self.generation == epoch:
                self.active = None
                self.busy = False

    async def watch(self, epoch: int, interval: int) -> None:
        try:
            while (
                self.generation == epoch
                and self.active == "demo"
                and time.monotonic() - self.started < 3600
            ):
                await asyncio.sleep(interval)
                async with self.lock:
                    if epoch != self.generation:
                        return
                    state = self.storage("demo")
                    self.verify(state)
                    self.storage("demo", state)
        except Exception:
            self.failure = "File verification stopped. Check the approved scope."
        finally:
            if self.generation == epoch:
                self.active = None

    async def close(self) -> None:
        self.generation += 1
        self.active = None
        self.busy = False
        if self.job:
            self.job.cancel()
            await asyncio.gather(self.job, return_exceptions=True)
            self.job = None

    async def command(self, p: Command) -> dict[str, Any]:
        mode = p.mode
        if mode == "local" and (
            not self.code
            or not p.code
            or not secrets.compare_digest(self.code.encode(), p.code.get_secret_value().encode())
        ):
            raise Problem("Local monitoring is locked", 403)
        async with self.lock:
            if self.active and self.active != mode and p.action != "status":
                raise Problem("Stop the other session first")
            if p.action == "stop":
                await self.close()
            if p.action in ("replace", "clear", "register", "baseline") and self.active:
                raise Problem("Stop collection first")
            if p.action in ("replace", "clear") and not p.confirm:
                raise Problem("Confirmation required")
            state = self.storage(mode)
            if p.action == "start":
                if self.active:
                    raise Problem("Already running")
                if (
                    not p.channels
                    or not set(p.channels) <= CHANNELS.keys()
                    or len(set(p.channels)) != len(p.channels)
                ):
                    raise Problem("Choose approved sources", 422)
                if mode == "local" and (not p.confirm or os.name != "nt" or p.watch):
                    raise Problem("Explicit Windows confirmation required")
                if p.watch and not state["baseline"]:
                    raise Problem("A file baseline is required")
                state.update(
                    interval=p.interval,
                    channels=list(CHANNELS) if mode == "demo" else p.channels,
                    watch=p.watch,
                    health={},
                )
                if mode == "demo":
                    merge(state, demo(now()))
                self.storage(mode, state)
                self.active = mode
                self.failure = None
                self.generation += 1
                self.started = time.monotonic()
                if mode == "local":
                    self.job = asyncio.create_task(self.poll(mode, self.generation))
                elif p.watch:
                    self.job = asyncio.create_task(self.watch(self.generation, p.interval))
            elif p.action == "clear":
                state = empty()
            elif p.action == "retention":
                if p.retention < state["retention"] and not p.confirm:
                    raise Problem("Confirm shorter retention")
                state.update(retention=p.retention, rows=state["rows"][: p.retention])
            elif p.action in ("register", "baseline", "replace", "verify"):
                if mode != "demo":
                    raise Problem("Test directory is isolated from Windows collection")
                if p.action == "register":
                    if state["baseline"] is not None:
                        raise Problem("Clear demonstration records before changing scope")
                    directory(self.root, ".integrity-lab", True)
                    scan(self.root, p.files)
                    state.update(files=p.files)
                elif p.action in ("baseline", "replace"):
                    if state["baseline"] is not None and p.action != "replace":
                        raise Problem("Use explicit replacement")
                    current = scan(self.root, state["files"])
                    if not current:
                        raise Problem("No approved test files present")
                    state.update(baseline=current, baseline_at=now())
                    self.verify(state)
                else:
                    self.verify(state)
            if p.action not in ("status", "start", "stop"):
                self.storage(mode, state)
            rows = state.pop("rows")
            return dict(
                **state,
                mode=mode,
                active=self.active or "disabled",
                busy=self.busy,
                error_message=self.failure,
                ready_for_local=bool(self.code) and os.name == "nt",
                count=len(rows),
                rows=rows[p.offset : p.offset + 25],
                categories=dict(Counter(x["category"] for x in rows)),
                volume=dict(Counter(x["utc"][:13] for x in rows)),
                allowed=FILES,
                sources=list(CHANNELS),
            )


def routes(monitor: Monitor, origin: str, port: int) -> APIRouter:
    api = APIRouter(prefix="/api/v1/endpoint", tags=["Endpoint"])

    @api.post("")
    async def endpoint(p: Command, request: Request) -> dict[str, Any]:
        if (
            request.headers.get("origin") != origin
            or request.headers.get("host") != f"127.0.0.1:{port}"
            or request.client is None
            or request.client.host != "127.0.0.1"
        ):
            raise Problem("Loopback only", 403)
        try:
            return await monitor.command(p)
        except OSError:
            raise Problem("Local storage or scope unavailable") from None

    return api
