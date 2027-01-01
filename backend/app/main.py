import json
import logging
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import VERSION
from app.agent_api import agent_routes
from app.benchmarks import Scheduler
from app.benchmarks import routes as scheduler_routes
from app.config import ROOT, Settings
from app.controller import Controller
from app.dashboard import routes as dashboard_routes
from app.db import database_engine, ready
from app.endpoint import Monitor
from app.endpoint import routes as endpoint_routes
from app.experiments import Runner
from app.experiments import routes as experiment_routes
from app.forensics import routes as forensic_routes
from app.investigator import Investigator
from app.investigator import routes as investigator_routes
from app.lab import Lab, Problem
from app.lab_api import routes
from app.ml import Supervisor
from app.ml import routes as ml_routes
from app.ollama import OllamaClient
from app.protection_api import routes as protection_routes
from app.shield import Shield
from app.soc_api import routes as soc_routes
from app.telemetry import Signal, ingest

log = logging.getLogger("aegis")
log.addHandler(logging.StreamHandler())
log.propagate = False


class Health(BaseModel):
    status: Literal["running", "ready", "unavailable"]


class Version(BaseModel):
    version: str = VERSION


class Status(Version):
    phase: Literal[13] = 13
    backend: Literal["available"] = "available"
    database: Literal["ready", "unavailable"]
    timestamp: datetime


def create_app(
    settings: Settings | None = None,
    client: OllamaClient | None = None,
    shield: Shield | None = None,
) -> FastAPI:
    config = settings or Settings()
    log.setLevel(config.log_level)
    engine = database_engine(config.database)

    lab = Lab(engine, config.sim_limits)
    lab.retention = config.event_retention
    manager = Controller(
        lab,
        client or OllamaClient(config.agent, config.ollama_enabled),
        shield or Shield(config.shield),
    )

    runner = Runner(manager)
    supervisor = Supervisor(lab)
    investigator = Investigator(manager)
    scheduler = Scheduler(runner)
    session = os.environ.pop("AEGIS_ENDPOINT_SESSION", "")
    monitor = Monitor(
        ROOT, session if len(session) >= 32 and config.app_env == "development" else ""
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            if ready(engine):
                manager.recover()
                runner.recover()
                supervisor.recover()
                investigator.recover()
                scheduler.recover()
            yield
        finally:
            await monitor.close()
            await scheduler.close()
            await investigator.close()
            await supervisor.close()
            await runner.close()
            await manager.close()
            engine.dispose()

    app = FastAPI(
        title=config.app_name, version=VERSION, lifespan=lifespan, docs_url=None, redoc_url=None
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_origin],
        allow_methods=["GET", "POST"],
        allow_headers=["X-State-Version", "X-Aegis-Agent"],
        expose_headers=["X-Request-ID"],
    )

    hosts = ["127.0.0.1", "localhost"]
    if settings is not None:
        hosts.append("testserver")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    def error(code: int, message: str) -> JSONResponse:
        return JSONResponse({"error": message}, status_code=code)

    @app.exception_handler(Problem)
    async def lab_error(_: Request, exc: Problem) -> JSONResponse:
        return error(exc.status, exc.message)

    @app.exception_handler(SQLAlchemyError)
    async def storage_error(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        return error(503, "Storage unavailable. Retry shortly.")

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return error(
            exc.status_code,
            {404: "Not found", 405: "Method not allowed"}.get(exc.status_code, "Request failed"),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return error(422, "Invalid input")

    @app.middleware("http")
    async def trace(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        identifier = uuid4().hex
        response: Response
        try:
            request.state.request_id = identifier
            if request.method == "POST" and request.url.path.startswith(
                tuple(
                    "/api/v1/" + x
                    for x in (
                        "agent",
                        "simulations",
                        "experiments",
                        "endpoint",
                        "investigator",
                        "benchmarks",
                        "evidence",
                        "soc",
                        "alerts",
                        "incidents",
                        "ml",
                        "detection",
                    )
                )
            ):
                length = request.headers.get("content-length", "")
                if request.headers.get("origin", config.frontend_origin) != config.frontend_origin:
                    response = error(403, "Origin rejected")
                elif (
                    "transfer-encoding" in request.headers
                    or not length.isdecimal()
                    or len(length) > 5
                    or int(length) > 4096
                ):
                    response = error(413, "Missing or excessive request length")
                elif not request.url.path.startswith("/api/v1/simulations"):
                    if request.headers.get("x-aegis-agent") != "1":
                        response = error(403, "Agent request header required")
                    elif request.url.path.rstrip("/").endswith(
                        ("/cancel", "/start", "/reset", "/activate", "/evaluate")
                    ) and int(length):
                        response = error(422, "Unexpected request body")
                    else:
                        response = await call_next(request)
                elif request.url.path.rstrip("/") != "/api/v1/simulations" and int(length):
                    response = error(422, "Unexpected request body")
                else:
                    response = await call_next(request)
            else:
                response = await call_next(request)
        except Exception:
            response = error(500, "Internal server error")
        if (
            response.status_code >= 500
            and not request.url.path.startswith("/api/v1/endpoint")
            and ready(engine)
        ):
            try:
                with lab.writer() as db:
                    ingest(
                        db,
                        Signal(
                            uid=identifier,
                            correlation=identifier,
                            category="application",
                            source="API",
                            action="request",
                            outcome=str(response.status_code),
                        ),
                    )
            except SQLAlchemyError:
                pass
        response.headers["X-Request-ID"] = identifier
        response.headers["Cache-Control"] = "no-store"
        log.log(
            logging.ERROR if response.status_code >= 500 else logging.INFO,
            json.dumps(
                dict(
                    timestamp=datetime.now(UTC).isoformat(),
                    request_id=identifier,
                    route=getattr(request.scope.get("route"), "path", "unknown"),
                    status=response.status_code,
                )
            ),
        )
        return response

    router = APIRouter(prefix="/api/v1")

    @router.get("/health")
    def health() -> Health:
        return Health(status="running")

    @router.get("/ready", responses={503: {"model": Health}})
    def readiness(response: Response) -> Health:
        if ready(engine):
            return Health(status="ready")
        response.status_code = 503
        return Health(status="unavailable")

    @router.get("/version")
    def version() -> Version:
        return Version()

    @router.get("/system/status")
    def status() -> Status:
        return Status(
            database="ready" if ready(engine) else "unavailable", timestamp=datetime.now(UTC)
        )

    app.include_router(router)
    app.include_router(dashboard_routes(lab))
    app.include_router(endpoint_routes(monitor, config.frontend_origin, config.backend_port))
    app.include_router(investigator_routes(investigator))
    app.include_router(forensic_routes(lab))
    app.include_router(scheduler_routes(scheduler))
    app.include_router(ml_routes(supervisor))
    app.include_router(soc_routes(lab, config.frontend_origin))
    app.include_router(experiment_routes(runner))
    app.include_router(routes(lab))
    app.include_router(agent_routes(manager))
    app.include_router(protection_routes(lab, manager.shield))
    if config.app_env == "development":

        @app.get("/docs", include_in_schema=False)
        def docs() -> FileResponse:
            return FileResponse(Path(__file__).with_name("docs.html"))

    return app
