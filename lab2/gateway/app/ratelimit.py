"""Rate limiting в Redis: фиксированное окно 60 с. Ключ rl:<клиент>:<номер минуты>, INCR + EXPIRE атомарно
(pipeline). Счётчик общий для всех экземпляров gateway (поэтому Redis, а не память процесса).
Если Redis недоступен — запросы пропускаются (fail-open) с предупреждением в логе: лучше временно без лимита,
чем сервис бронирования, который не открывается."""
from __future__ import annotations

import logging
import time

log = logging.getLogger("ratelimit")
WINDOW = 60


class RateLimiter:
    def __init__(self, url: str, enabled: bool = True):
        self.url, self.enabled = url, enabled
        self.redis = None

    async def start(self) -> None:
        if not self.enabled:
            return
        import redis.asyncio as aioredis
        self.redis = aioredis.from_url(self.url, decode_responses=True, socket_timeout=0.5,
                                       socket_connect_timeout=0.5)

    async def close(self) -> None:
        if self.redis:
            await self.redis.aclose()

    async def ping(self) -> None:
        if self.redis:
            await self.redis.ping()

    @staticmethod
    def retry_after() -> int:
        return WINDOW - int(time.time()) % WINDOW

    async def hit(self, key: str, limit: int) -> tuple[bool, int]:
        if not self.redis:
            return True, limit
        k = f"rl:{key}:{int(time.time()) // WINDOW}"
        try:
            async with self.redis.pipeline(transaction=True) as p:
                count, _ = await p.incr(k).expire(k, WINDOW + 5).execute()
        except Exception as e:  # noqa: BLE001
            log.warning("rate limiter unavailable, allowing request", extra={"error": type(e).__name__})
            return True, limit
        return count <= limit, limit - count
