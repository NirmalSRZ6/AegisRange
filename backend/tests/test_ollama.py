import asyncio
import json
from typing import Any

import httpx2 as http
import pytest

from app.agent_store import AgentConfig
from app.ollama import Invalid, Offline, OllamaClient

CFG = AgentConfig()


@pytest.mark.parametrize(
    "mode", ["ready", "missing", "unsupported", "offline", "disabled", "remote", "invalid"]
)
def test_discovery(mode: str) -> None:
    hits = []

    def handle(r: http.Request) -> http.Response:
        hits.append(r.url.path)
        assert r.url.host == "127.0.0.1"
        if mode == "offline":
            raise http.ConnectError("offline")
        if mode == "invalid":
            return http.Response(200, content=b"x")
        model = dict(name=CFG.model, digest="fixture", size=1)
        return http.Response(
            200,
            json={
                "version": "v",
                "models": [] if mode == "missing" else [model],
                "capabilities": [] if mode == "unsupported" else ["tools"],
                "remote_model": mode == "remote",
            },
        )

    client = OllamaClient(CFG, mode != "disabled", http.MockTransport(handle))
    s = asyncio.run(client.status())
    assert s.ready == (mode == "ready")
    assert s.available == (mode in ("ready", "unsupported"))
    if mode in ("offline", "disabled", "invalid"):
        assert s.service == mode
    if mode == "offline":
        assert len(hits) == 2
    if mode == "disabled":
        assert not hits


def stream(**values: Any) -> bytes:
    return (json.dumps({"done": True, **values}) + "\n").encode()


def test_native() -> None:
    def handle(r: http.Request) -> http.Response:
        obj = json.loads(r.content)
        assert len(obj["tools"]) == 9 and obj["stream"]
        return http.Response(
            200,
            content=stream(
                message={
                    "thinking": "private",
                    "tool_calls": [
                        {"function": {"name": "list_documents", "arguments": {}, "index": 0}}
                    ],
                },
                eval_count=4,
            ),
        )

    result = asyncio.run(OllamaClient(CFG, transport=http.MockTransport(handle)).chat([]))
    assert result.calls[0].name == "list_documents" and result.metrics["eval_count"] == 4
    assert "private" not in result.model_dump_json() and "prompt_eval_count" not in result.metrics


@pytest.mark.parametrize(
    "data",
    [
        b"bad\n",
        stream(message={}),
        stream(message={"content": "<think>private</think>"}),
        stream(message={"content": "a"}, done=False),
        stream(message={"content": "x" * 5000}),
        stream(message={"tool_calls": [{"function": {"name": "bad", "arguments": "abc"}}]}),
        stream(message={"content": "cut"}, done_reason="length"),
    ],
)
def test_invalid(data: bytes) -> None:
    transport = http.MockTransport(lambda _: http.Response(200, content=data))
    with pytest.raises(Invalid):
        asyncio.run(OllamaClient(AgentConfig(response_bytes=4096), transport=transport).chat([]))


@pytest.mark.parametrize(
    ("source", "error"),
    [
        (http.ConnectError, Offline),
        (http.ReadTimeout, TimeoutError),
        (asyncio.CancelledError, asyncio.CancelledError),
    ],
)
def test_errors(source: type[BaseException], error: type[BaseException]) -> None:
    def handle(r: http.Request) -> http.Response:
        raise source("fixture")

    with pytest.raises(error):
        asyncio.run(OllamaClient(CFG, transport=http.MockTransport(handle)).chat([]))
