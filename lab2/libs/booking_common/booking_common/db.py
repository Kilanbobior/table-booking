"""Подключение к БД сервиса (у каждого сервиса — своя база и свой пользователь Postgres).
При старте ждём, пока БД станет доступна: в docker-compose контейнер Postgres поднимается дольше сервисов."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

log = logging.getLogger("db")


def make_engine(url: str) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    kwargs = {"pool_pre_ping": True}
    if url.startswith("postgresql"):
        kwargs.update(pool_size=5, max_overflow=5, pool_timeout=5)
    engine = create_async_engine(url, **kwargs)
    return engine, async_sessionmaker(engine, expire_on_commit=False)


async def init_db(engine: AsyncEngine, base: type[DeclarativeBase], retries: int = 30) -> None:
    """Создаёт таблицы (create_all). Для учебного проекта этого достаточно; в продакшене — Alembic-миграции."""
    for attempt in range(1, retries + 1):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(base.metadata.create_all)
            log.info("database ready")
            return
        except Exception as e:  # noqa: BLE001 — при старте любая ошибка подключения = «ещё не готова»
            if attempt == retries:
                raise
            log.warning("database not ready (%s), retry %d/%d", type(e).__name__, attempt, retries)
            await asyncio.sleep(min(2.0, 0.2 * attempt))


async def db_ping(sessionmaker: async_sessionmaker[AsyncSession]) -> None:
    async with sessionmaker() as s:
        await s.execute(text("SELECT 1"))


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessionmaker() as session:
        yield session
