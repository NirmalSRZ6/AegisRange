"""A standalone, read-only viewer. This module never imports the research application."""

import hashlib
import json
import sys
import threading
from collections.abc import Awaitable, Callable
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / ".run" / "showcase"
FILES = {
    "/": ("demo.html", "text/html"),
    "/showcase.js": ("showcase.js", "text/javascript"),
    "/showcase.css": ("showcase.css", "text/css"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}
POLICY = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"


def load() -> bytes:
    raw = (HERE / "recordings.json").read_bytes()
    if len(raw) > 65536 or hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Check public recordings")
    data = json.loads(raw)
    if data["origin"] != "Recorded synthetic fixtures" or len(data["cases"]) > 8:
        raise ValueError("Invalid recording set")
    return raw


DIGEST = "cdf10b28ee5e453b9541bad8acf531f1a64de83bba4865389ce1df26dbb8f8bc"


def create() -> FastAPI:
    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None, redirect_slashes=False)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )
    payload = load()
    pages: dict[str, tuple[bytes, str]] = {}
    for route, (name, mime) in FILES.items():
        path = PUBLIC / name
        if path.exists():
            if path.resolve() != path or path.stat().st_nlink != 1 or path.stat().st_size > 800000:
                raise ValueError("Invalid viewer asset")
            pages[route] = (path.read_bytes(), mime)

    @app.middleware("http")
    async def gate(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if (
            request.method != "GET"
            or request.url.query
            or "transfer-encoding" in request.headers
            or request.headers.get("content-length", "0") != "0"
        ):
            response = Response(status_code=405)
        else:
            response = await call_next(request)
        response.headers.update(
            {
                "Content-Security-Policy": POLICY,
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            }
        )
        return response

    @app.get("/sample.json")
    async def sample() -> Response:
        return Response(
            payload, media_type="application/json", headers={"X-Content-SHA256": DIGEST}
        )

    @app.get("/report.json")
    async def report() -> Response:
        return Response(
            payload,
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="aegisrange-synthetic.json"'},
        )

    @app.get("/{asset:path}")
    async def static(asset: str) -> Response:
        page = pages.get("/" + asset)
        if not page:
            return Response(status_code=404)
        return Response(page[0], media_type=page[1])

    return app


if __name__ == "__main__":
    if not all((PUBLIC / file).is_file() for file, _ in FILES.values()):
        raise SystemExit("Build the demonstration bundle first.")
    server = uvicorn.Server(
        uvicorn.Config(
            create(),
            host="127.0.0.1",
            port=8173,
            access_log=False,
            ws="none",
            limit_concurrency=24,
            timeout_graceful_shutdown=10,
        )
    )

    def watch() -> None:
        sys.stdin.read()
        server.should_exit = True

    threading.Thread(target=watch, daemon=True).start()
    server.run()
