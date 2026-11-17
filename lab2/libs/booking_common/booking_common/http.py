"""Синхронное взаимодействие сервис → сервис по REST.

ServiceClient:
  * таймаут на каждый запрос (по умолчанию 5 с) — зависший сервис не подвешивает вызывающего;
  * повторы с backoff только для идемпотентных запросов (GET);
  * пробрасывает X-Request-ID (трассировка) и X-Internal-Token (доступ к /internal/*);
  * переводит сетевые ошибки в понятные клиенту: таймаут → 504, недоступен → 503, 5xx → 502;
    4xx другого сервиса (404, 409, 400) пробрасываются с его кодом и сообщением."""
from __future__ import annotations

import asyncio
import logging

import httpx

from booking_common.context import get_request_id
from booking_common.errors import AppError, UpstreamError

log = logging.getLogger("http")


class ServiceClient:
    def __init__(self, name: str, base_url: str, internal_token: str, timeout: float = 5.0, retries: int = 2,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.name = name
        self.retries = retries
        self.client = httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=timeout, transport=transport,
                                        headers={"X-Internal-Token": internal_token})

    async def close(self) -> None:
        await self.client.aclose()

    async def request(self, method: str, path: str, **kw) -> dict | list | None:
        headers = kw.pop("headers", {}) or {}
        if rid := get_request_id():
            headers["X-Request-ID"] = rid
        attempts = 1 + (self.retries if method.upper() == "GET" else 0)
        for attempt in range(1, attempts + 1):
            try:
                r = await self.client.request(method, path, headers=headers, **kw)
            except httpx.TimeoutException:
                err = UpstreamError(f"{self.name} did not respond in time", status_code=504, code="upstream_timeout")
            except httpx.TransportError:
                err = UpstreamError(f"{self.name} is unavailable", status_code=503, code="upstream_unavailable")
            else:
                if r.status_code < 400:
                    return r.json() if r.content else None
                if r.status_code < 500:
                    try:
                        e = r.json()["error"]
                        raise AppError(e["message"], code=e["code"], status_code=r.status_code, details=e.get("details"))
                    except (ValueError, KeyError, TypeError):
                        raise AppError(f"{self.name} rejected the request", status_code=r.status_code)
                err = UpstreamError(f"{self.name} failed ({r.status_code})", status_code=502, code="upstream_error")
            log.warning("upstream call failed", extra={"upstream": self.name, "path": path, "attempt": attempt,
                                                       "error": err.code})
            if attempt < attempts:
                await asyncio.sleep(0.2 * 2 ** (attempt - 1))
        raise err

    async def get(self, path: str, **kw):
        return await self.request("GET", path, **kw)

    async def post(self, path: str, **kw):
        return await self.request("POST", path, **kw)
