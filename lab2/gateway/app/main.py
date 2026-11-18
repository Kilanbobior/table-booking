"""API Gateway — единая точка входа для клиентов.

Отвечает за:
  * routing        — /api/<ресурс>/… → нужный сервис (таблица ROUTES); /internal/* наружу не пропускается;
  * authentication — проверяет JWT (подпись RS256, срок, issuer) до того, как запрос дойдёт до сервиса;
                     детальная авторизация (роль admin, «своя бронь») — в самих сервисах;
  * rate limiting  — Redis, фиксированное окно 1 мин: на пользователя/IP и отдельно строже — на вход и регистрацию;
  * aggregation    — GET /api/bookings/{id}/summary собирает бронь + депозит из двух сервисов параллельно;
  * logging        — JSON-лог каждого запроса с request_id, сервисом, статусом и временем;
  * документация   — /docs: Swagger UI со спецификациями всех сервисов (выпадающий список).
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from app.config import settings
from app.ratelimit import RateLimiter
from booking_common.app import request_context_middleware
from booking_common.context import get_request_id, user_id_var
from booking_common.errors import NotFound, UpstreamError, error_response, install_error_handlers
from booking_common.logs import setup_logging
from booking_common.security import PublicKeyProvider, TokenVerifier, bearer_token

setup_logging(settings.service_name, settings.log_level)
log = logging.getLogger("gateway")

# префикс пути → сервис (первое совпадение)
ROUTES: list[tuple[str, str]] = [
    ("/api/auth", "auth"), ("/api/users", "user"), ("/api/restaurants", "restaurant"), ("/api/cuisines", "restaurant"),
    ("/api/bookings", "booking"), ("/api/payments", "payment"), ("/api/notifications", "notification"),
]
# доступно без токена
PUBLIC: list[tuple[str, re.Pattern]] = [
    ("POST", re.compile(r"^/api/auth/(register|login|refresh|logout)$")),
    ("GET", re.compile(r"^/api/auth/public-key$")),
    ("GET", re.compile(r"^/api/(restaurants|cuisines)(/.*)?$")),
]
AUTH_LIMITED = re.compile(r"^/api/auth/(register|login)$")
HOP_BY_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers",
              "transfer-encoding", "upgrade", "content-length", "content-encoding", "host"}
# заголовки, которые выставляет только gateway (клиент не может их подделать)
GATEWAY_SET = {"x-request-id", "x-forwarded-for", "x-user-id", "x-user-role", "x-internal-token"}


def resolve(path: str) -> str | None:
    for prefix, svc in ROUTES:
        if path == prefix or path.startswith(prefix + "/"):
            return svc
    return None


def is_public(method: str, path: str) -> bool:
    return any(method == m and rx.match(path) for m, rx in PUBLIC)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=settings.upstream_timeout, follow_redirects=False)
    app.state.limiter = RateLimiter(settings.redis_url, enabled=settings.rate_limit_enabled)
    await app.state.limiter.start()
    log.info("gateway started", extra={"services": settings.services})
    yield
    await app.state.http.aclose()
    await app.state.limiter.close()


app = FastAPI(title="TableBook — API Gateway", version="1.0.0", lifespan=lifespan, docs_url=None, redoc_url=None,
              openapi_url="/openapi/gateway.json",
              description="Единая точка входа. Спецификации всех сервисов — в /docs (список вверху справа).")
app.state.settings = settings
app.state.verifier = TokenVerifier(PublicKeyProvider(settings.auth_service_url), settings.jwt_issuer,
                                   settings.jwt_audience)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Request-ID"])
request_context_middleware(app)
install_error_handlers(app)


# ── служебные эндпоинты ─────────────────────────────────────────────────────────────────────────────
@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "service": settings.service_name}


@app.get("/ready", tags=["health"])
async def ready():
    try:
        await app.state.limiter.ping()
        return {"status": "ready", "service": settings.service_name, "checks": {"redis": "ok"}}
    except Exception as e:  # noqa: BLE001
        return JSONResponse({"status": "not_ready", "checks": {"redis": f"fail: {type(e).__name__}"}}, status_code=503)


@app.get("/api/status", tags=["health"], summary="Состояние всех сервисов (их /ready)")
async def status():
    async def probe(name: str, url: str):
        t = time.perf_counter()
        try:
            r = await app.state.http.get(f"{url}/ready", timeout=3.0)
            body = r.json()
            return name, {"status": body.get("status", r.status_code), "checks": body.get("checks"),
                          "latency_ms": round((time.perf_counter() - t) * 1000, 1)}
        except (httpx.HTTPError, ValueError) as e:
            return name, {"status": "down", "error": type(e).__name__}
    results = dict(await asyncio.gather(*(probe(n, u) for n, u in settings.services.items())))
    ok = all(v["status"] == "ready" for v in results.values())
    return JSONResponse({"status": "ok" if ok else "degraded", "services": results}, status_code=200 if ok else 503)


# ── aggregation ─────────────────────────────────────────────────────────────────────────────────────
@app.get("/api/bookings/{booking_id}/summary", tags=["aggregation"],
         summary="Бронь + депозит одним запросом (gateway опрашивает booking- и payment-service параллельно)")
async def booking_summary(booking_id: str, request: Request):
    principal = await authenticate(request)
    headers = {"Authorization": request.headers["authorization"], "X-Request-ID": get_request_id() or ""}
    booking_req = app.state.http.get(f"{settings.booking_service_url}/api/bookings/{booking_id}", headers=headers)
    pay_req = app.state.http.get(f"{settings.payment_service_url}/api/payments/{booking_id}", headers=headers)
    booking_r, pay_r = await asyncio.gather(booking_req, pay_req, return_exceptions=True)
    if isinstance(booking_r, Exception):
        raise UpstreamError("booking-service is unavailable", status_code=503, code="upstream_unavailable")
    if booking_r.status_code != 200:
        return Response(booking_r.content, status_code=booking_r.status_code, media_type="application/json")
    result = {"booking": booking_r.json(), "payment": None, "warnings": []}
    if isinstance(pay_r, Exception) or pay_r.status_code >= 500:
        result["warnings"].append("payment-service is unavailable, payment info omitted")   # частичный ответ
    elif pay_r.status_code == 200:
        result["payment"] = pay_r.json()
    log.info("booking summary aggregated", extra={"booking_id": booking_id, "user": principal.user_id})
    return result


# ── документация ────────────────────────────────────────────────────────────────────────────────────
@app.get("/openapi/{service}.json", include_in_schema=False)
async def service_openapi(service: str):
    url = settings.services.get(service)
    if not url:
        raise NotFound("Unknown service")
    try:
        spec = (await app.state.http.get(f"{url}/openapi.json", timeout=5.0)).json()
    except (httpx.HTTPError, ValueError):
        raise UpstreamError(f"{service}-service is unavailable", status_code=503, code="upstream_unavailable")
    spec["paths"] = {p: v for p, v in spec.get("paths", {}).items() if not p.startswith("/internal")}
    spec["servers"] = [{"url": "/", "description": "через API Gateway"}]
    return spec


SWAGGER = """<!doctype html><html><head><meta charset="utf-8"><title>TableBook API</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui.css"></head>
<body><div id="ui"></div><script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-bundle.js"></script>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-standalone-preset.js"></script>
<script>SwaggerUIBundle({dom_id:'#ui', layout:'StandaloneLayout', persistAuthorization:true,
presets:[SwaggerUIBundle.presets.apis, SwaggerUIStandalonePreset], urls:[%s]});</script></body></html>"""


@app.get("/docs", include_in_schema=False)
async def docs():
    names = ["auth", "user", "restaurant", "booking", "payment", "notification", "gateway"]
    urls = ",".join(f'{{url:"/openapi/{n}.json",name:"{n}{"" if n == "gateway" else "-service"}"}}' for n in names)
    return HTMLResponse(SWAGGER % urls)


# ── проксирование ───────────────────────────────────────────────────────────────────────────────────
async def authenticate(request: Request):
    token = bearer_token(request)
    if not token:
        from booking_common.errors import Unauthorized
        raise Unauthorized("Missing bearer token", headers={"WWW-Authenticate": "Bearer"})
    principal = await app.state.verifier.verify(token)
    user_id_var.set(principal.user_id)
    return principal


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
async def proxy(path: str, request: Request):
    path = "/" + path
    service = resolve(path)
    if service is None:                       # в т.ч. /internal/* — только внутри docker-сети
        raise NotFound(f"No route for {path}", code="route_not_found")
    method = request.method
    principal = None if is_public(method, path) else await authenticate(request)

    # rate limiting
    lim = app.state.limiter
    if AUTH_LIMITED.match(path):
        allowed, remaining = await lim.hit(f"auth:{client_ip(request)}", settings.auth_rate_limit_per_minute)
        limit = settings.auth_rate_limit_per_minute
    else:
        key = f"user:{principal.user_id}" if principal else f"ip:{client_ip(request)}"
        allowed, remaining = await lim.hit(key, settings.rate_limit_per_minute)
        limit = settings.rate_limit_per_minute
    rl_headers = {"X-RateLimit-Limit": str(limit), "X-RateLimit-Remaining": str(max(remaining, 0))}
    if not allowed:
        return error_response(429, "rate_limited", "Too many requests, slow down", headers={**rl_headers,
                              "Retry-After": str(lim.retry_after())})

    headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP | GATEWAY_SET}
    headers["X-Request-ID"] = get_request_id() or ""
    headers["X-Forwarded-For"] = client_ip(request)
    if principal:
        headers["X-User-Id"], headers["X-User-Role"] = principal.user_id, principal.role
    url = settings.services[service] + path
    t = time.perf_counter()
    try:
        upstream = await app.state.http.request(method, url, params=request.query_params, headers=headers,
                                                content=await request.body())
    except httpx.TimeoutException:
        log.warning("upstream timeout", extra={"upstream": service, "path": path})
        return error_response(504, "upstream_timeout", f"{service}-service did not respond in time")
    except httpx.TransportError:
        log.warning("upstream unavailable", extra={"upstream": service, "path": path})
        return error_response(503, "service_unavailable", f"{service}-service is unavailable")
    log.info("proxied", extra={"upstream": service, "path": path, "upstream_status": upstream.status_code,
                               "upstream_ms": round((time.perf_counter() - t) * 1000, 1)})
    out_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in HOP_BY_HOP | {"x-request-id"}}
    out_headers.update(rl_headers)
    return Response(upstream.content, status_code=upstream.status_code, headers=out_headers)
