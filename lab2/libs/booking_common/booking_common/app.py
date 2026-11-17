"""Фабрика FastAPI-приложения: всё общее для сервисов подключается здесь, бизнес-код сервиса — в его routes.

Что получает каждый сервис:
  * JSON-логи + middleware с X-Request-ID и логом каждого запроса (метод, путь, статус, время);
  * единые обработчики ошибок;
  * GET /health (жив ли процесс) и GET /ready (готов ли: БД, брокер, …);
  * жизненный цикл: ожидание БД → create_all → подключение к брокеру → подписки → outbox relay."""
from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from booking_common.context import new_request_id, request_id_var, user_id_var
from booking_common.db import db_ping, init_db, make_engine
from booking_common.errors import install_error_handlers
from booking_common.events import EventBus, create_bus
from booking_common.logs import setup_logging
from booking_common.outbox import Outbox, OutboxRelay, idempotent_handler, outbox_models
from booking_common.security import PublicKeyProvider, TokenVerifier

log = logging.getLogger("app")

ReadyCheck = Callable[[], Awaitable[None]]


@dataclass
class ServiceSpec:
    settings: object
    title: str
    description: str
    base: type                                                   # DeclarativeBase сервиса
    subscriptions: dict[str, Callable] = field(default_factory=dict)   # тип события → fn(session, event, app)
    on_startup: Callable[[FastAPI], Awaitable[None]] | None = None
    on_shutdown: Callable[[FastAPI], Awaitable[None]] | None = None
    key_provider: PublicKeyProvider | None = None                # auth-service подставляет свои ключи
    bus: EventBus | None = None                                  # тесты подставляют InMemoryBus
    version: str = "1.0.0"


def request_context_middleware(app: FastAPI) -> None:
    access = logging.getLogger("access")

    @app.middleware("http")
    async def _ctx(request: Request, call_next):
        rid = request.headers.get("x-request-id") or new_request_id()
        request_id_var.set(rid)
        user_id_var.set(None)
        start = time.perf_counter()
        response = await call_next(request)
        ms = round((time.perf_counter() - start) * 1000, 1)
        response.headers["X-Request-ID"] = rid
        quiet = request.url.path in ("/health", "/ready")
        access.log(logging.DEBUG if quiet else logging.INFO, "%s %s -> %d", request.method, request.url.path,
                   response.status_code, extra={"method": request.method, "path": request.url.path,
                                                "status": response.status_code, "duration_ms": ms})
        return response


def create_service_app(spec: ServiceSpec) -> FastAPI:
    s = spec.settings
    setup_logging(s.service_name, s.log_level)
    Outbox_, Inbox_ = outbox_models(spec.base)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine, sm = make_engine(s.database_url)
        app.state.engine, app.state.sessionmaker = engine, sm
        await init_db(engine, spec.base, s.db_connect_retries)
        bus = spec.bus or create_bus(s)
        await bus.start()
        app.state.bus = bus
        relay = OutboxRelay(app.state.outbox, sm, bus)
        app.state.relay = relay
        relay.start()
        if spec.subscriptions:
            handlers = {t: idempotent_handler(sm, Inbox_, (lambda sess, ev, fn=fn: fn(sess, ev, app)))
                        for t, fn in spec.subscriptions.items()}

            async def route(event):
                await handlers[event["type"]](event)
            await bus.subscribe(s.service_name, list(spec.subscriptions), route)
        if spec.on_startup:
            await spec.on_startup(app)
        log.info("service started", extra={"broker": bus.name})
        yield
        if spec.on_shutdown:
            await spec.on_shutdown(app)
        await relay.stop()
        await bus.close()
        await engine.dispose()

    app = FastAPI(title=spec.title, description=spec.description, version=spec.version, lifespan=lifespan,
                  openapi_tags=None)
    app.state.settings = s
    app.state.outbox = Outbox(Outbox_, s.service_name)
    app.state.ready_checks = {}
    app.state.verifier = TokenVerifier(spec.key_provider or PublicKeyProvider(s.auth_url), s.jwt_issuer,
                                       s.jwt_audience)
    request_context_middleware(app)
    install_error_handlers(app)

    @app.get("/health", tags=["health"], summary="Liveness: процесс жив")
    async def health():
        return {"status": "ok", "service": s.service_name}

    @app.get("/ready", tags=["health"], summary="Readiness: БД и брокер доступны")
    async def ready(request: Request):
        checks = {"database": lambda: db_ping(request.app.state.sessionmaker),
                  "broker": lambda: request.app.state.bus.ping(), **request.app.state.ready_checks}
        result, ok = {}, True
        for name, fn in checks.items():
            try:
                await fn()
                result[name] = "ok"
            except Exception as e:  # noqa: BLE001
                ok = False
                result[name] = f"fail: {type(e).__name__}"
        return JSONResponse({"status": "ready" if ok else "not_ready", "service": s.service_name,
                             "checks": result}, status_code=200 if ok else 503)

    return app
