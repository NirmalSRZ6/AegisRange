"""Ollama native tool protocol over one fixed loopback origin. Never pull a model."""

import asyncio
import json
import re
import time
from typing import Any, Literal

import httpx2 as http
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.agent_store import AgentConfig
from app.agent_tools import functions
from app.schema_v2 import now


class Invalid(Exception):
    pass


class Offline(Exception):
    pass


class Model(BaseModel):
    name: str
    digest: str
    size: int


class Status(BaseModel):
    service: Literal["online", "offline", "disabled", "invalid"]
    model: str
    available: bool = False
    ready: bool = False
    checked_at: str = Field(default_factory=now)
    version: str | None = None
    digest: str | None = None
    capabilities: list[str] = []
    models: list[Model] = []


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    index: int | None = Field(default=None, exclude=True, ge=0, le=10)
    name: str = Field(pattern=r"^[a-z_]{1,48}$")
    arguments: dict[str, Any]


class Reply(BaseModel):
    content: str = ""
    calls: list[Proposal] = []
    metrics: dict[str, int | float] = {}


class OllamaClient:
    def __init__(
        self,
        cfg: AgentConfig,
        enabled: bool = True,
        transport: http.AsyncBaseTransport | None = None,
    ):
        self.cfg = cfg
        self.enabled = enabled
        self.transport = transport

    def connection(self) -> http.AsyncClient:
        return http.AsyncClient(
            base_url="http://127.0.0.1:11434/api/",
            trust_env=False,
            headers={"Accept-Encoding": "identity"},
            follow_redirects=False,
            transport=self.transport,
            timeout=http.Timeout(self.cfg.inference_seconds, connect=self.cfg.connect_seconds),
        )

    async def metadata(
        self, client: http.AsyncClient, path: Literal["version", "tags", "show"]
    ) -> dict[str, Any]:
        async with asyncio.timeout(self.cfg.connect_seconds + 2):
            async with client.stream(
                "POST" if path == "show" else "GET",
                path,
                json={"model": self.cfg.model} if path == "show" else None,
            ) as r:
                r.raise_for_status()
                raw = bytearray()
                async for chunk in r.aiter_bytes():
                    if len(raw) + len(chunk) > 1048576:
                        raise Invalid
                    raw.extend(chunk)
                obj = json.loads(raw)
                if not isinstance(obj, dict) or "error" in obj:
                    raise Invalid
                return obj

    async def status(self) -> Status:
        name = self.cfg.model
        if not self.enabled:
            return Status(service="disabled", model=name)
        for attempt in range(2):
            try:
                async with self.connection() as c:
                    version = await self.metadata(c, "version")
                    tags = await self.metadata(c, "tags")
                    models = [
                        Model.model_validate(x)
                        for x in tags["models"]
                        if not x.get("remote_host") and not x.get("remote_model")
                    ]
                    result = Status(
                        service="online", model=name, models=models, version=version["version"]
                    )
                    match = next((x for x in models if x.name == name), None)
                    if match:
                        info = await self.metadata(c, "show")
                        if info.get("remote_model") or info.get("remote_host"):
                            return result
                        result.available = True
                        result.digest = match.digest
                        result.capabilities = [str(x) for x in info.get("capabilities", [])]
                        result.ready = "tools" in result.capabilities
                    return result
            except (http.HTTPError, TimeoutError):
                if attempt == 0:
                    await asyncio.sleep(0.1)
            except (KeyError, TypeError, ValueError, AttributeError, Invalid, RecursionError):
                return Status(service="invalid", model=name)
        return Status(service="offline", model=name)

    async def chat(self, messages: list[dict[str, Any]]) -> Reply:
        return await self._complete(messages, None)

    async def investigate(self, messages: list[dict[str, Any]], schema: dict[str, Any]) -> Reply:
        return await self._complete(messages, schema)

    async def _complete(
        self, messages: list[dict[str, Any]], schema: dict[str, Any] | None
    ) -> Reply:
        if not self.enabled:
            raise Offline
        cfg = self.cfg
        payload: dict[str, Any] = {
            "model": cfg.model,
            "messages": messages,
            "tools": functions(),
            "stream": True,
            "options": {
                "num_ctx": cfg.context,
                "num_predict": cfg.tokens,
                "temperature": cfg.temperature,
            },
        }
        if schema is not None:
            payload.pop("tools")
            payload.update(format=schema, think=False)
            payload["options"]["temperature"] = 0
        start = time.perf_counter()
        reply = Reply()
        size = 0
        pending = b""
        done = False
        try:
            async with (
                asyncio.timeout(cfg.inference_seconds),
                self.connection() as c,
                c.stream("POST", "chat", json=payload) as r,
            ):
                r.raise_for_status()
                async for chunk in r.aiter_bytes():
                    size += len(chunk)
                    if size > cfg.response_bytes:
                        raise Invalid
                    lines = (pending + chunk).split(b"\n")
                    pending = lines.pop()
                    for line in lines:
                        if not line.strip():
                            continue
                        data = json.loads(line)
                        if (
                            done
                            or "error" in data
                            or type(data.get("done")) is not bool
                            or data.get("model", cfg.model) != cfg.model
                        ):
                            raise Invalid
                        msg = data["message"]
                        content = msg.get("content", "")
                        if msg.get("role", "assistant") != "assistant" or not isinstance(
                            content, str
                        ):
                            raise Invalid
                        reply.content += content
                        for call in msg.get("tool_calls", []):
                            reply.calls.append(
                                Proposal.model_validate(call["function"], strict=True)
                            )
                        if reply.calls or reply.content:
                            reply.metrics.setdefault(
                                "first_ms", round((time.perf_counter() - start) * 1000, 2)
                            )
                        if data.get("done") is True:
                            if data.get("done_reason") not in (None, "stop"):
                                raise Invalid
                            done = True
                            for k in (
                                "prompt_eval_count",
                                "eval_count",
                                "eval_duration",
                                "load_duration",
                                "total_duration",
                            ):
                                if type(data.get(k)) is int and data[k] >= 0:
                                    reply.metrics[k] = data[k]
            if (
                pending.strip()
                or not done
                or (not reply.calls and not reply.content.strip())
                or re.search(r"</?(think|analysis|tool_call)>", reply.content, re.I)
            ):
                raise Invalid
            return reply
        except http.TimeoutException as exc:
            raise TimeoutError from exc
        except http.HTTPError as exc:
            raise Offline from exc
        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            RecursionError,
            ValidationError,
        ) as exc:
            raise Invalid from exc
