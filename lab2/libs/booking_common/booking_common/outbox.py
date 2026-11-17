"""Transactional outbox + idempotent inbox.

Проблема: «сохранили бронь в БД, а опубликовать booking.created не смогли (RabbitMQ лежит)» — данные и события
расходятся. Решение (outbox): событие записывается в таблицу outbox В ТОЙ ЖЕ транзакции, что и изменение данных.
Фоновая задача OutboxRelay публикует неотправленные события и отмечает их. Если брокер недоступен — события
ждут в таблице и уйдут, когда он вернётся.

Обратная сторона — доставка «хотя бы один раз», поэтому потребитель хранит id обработанных событий
(inbox) и пропускает повторы."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from booking_common.events import Event, EventBus, Handler, make_event

log = logging.getLogger("outbox")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class OutboxMixin:
    __tablename__ = "outbox"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    type: Mapped[str] = mapped_column(String(64), index=True)
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class InboxMixin:
    __tablename__ = "processed_events"
    event_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    type: Mapped[str] = mapped_column(String(64))
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


_MODELS: dict[type, tuple] = {}


def outbox_models(base):
    """Создаёт (один раз на сервис) таблицы outbox и processed_events в БД конкретного сервиса."""
    if base not in _MODELS:
        _MODELS[base] = (type("OutboxEvent", (OutboxMixin, base), {}),
                         type("ProcessedEvent", (InboxMixin, base), {}))
    return _MODELS[base]


class Outbox:
    def __init__(self, model, producer: str):
        self.model, self.producer = model, producer
        self.wakeup = asyncio.Event()

    def add(self, session: AsyncSession, type_: str, data: dict) -> Event:
        """Добавить событие в текущую транзакцию. Будет опубликовано после commit."""
        event = make_event(type_, data, self.producer)
        session.add(self.model(id=event["event_id"], type=type_, payload=event))
        self.wakeup.set()
        return event


class OutboxRelay:
    def __init__(self, outbox: Outbox, sessionmaker: async_sessionmaker, bus: EventBus, interval: float = 1.0):
        self.outbox, self.sm, self.bus, self.interval = outbox, sessionmaker, bus, interval
        self.task: asyncio.Task | None = None
        self._lock: asyncio.Lock | None = None

    async def flush(self) -> int:
        # один flush за раз в процессе: фоновая задача и явный вызов не должны работать с outbox одновременно
        if self._lock is None:
            self._lock = asyncio.Lock()
        async with self._lock:
            return await self._flush()

    async def _flush(self) -> int:
        M = self.outbox.model
        sent = 0
        async with self.sm() as s:
            # FOR UPDATE SKIP LOCKED: при нескольких репликах сервиса каждая берёт свои строки (в Postgres;
            # SQLite в тестах это игнорирует)
            rows = (await s.execute(select(M).where(M.published_at.is_(None)).order_by(M.created_at).limit(100)
                                    .with_for_update(skip_locked=True))).scalars().all()
            for row in rows:
                try:
                    await self.bus.publish(row.payload)
                except Exception:  # noqa: BLE001 — брокер недоступен: оставляем, попробуем позже
                    row.attempts += 1
                    log.warning("publish failed, will retry", extra={"event_type": row.type, "attempts": row.attempts})
                    break
                row.published_at = _now()
                sent += 1
                log.info("event published", extra={"event_type": row.type, "event_id": row.id,
                                                   "request_id": row.payload.get("request_id")})
            await s.commit()
        return sent

    async def _run(self) -> None:
        while True:
            try:
                await asyncio.wait_for(self.outbox.wakeup.wait(), timeout=self.interval)
            except asyncio.TimeoutError:
                pass
            self.outbox.wakeup.clear()
            await asyncio.sleep(0.05)          # даём транзакции, которая разбудила relay, закоммититься
            try:
                await self.flush()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                log.exception("outbox relay error")
                await asyncio.sleep(self.interval)

    def start(self) -> None:
        self.task = asyncio.create_task(self._run(), name="outbox-relay")

    async def stop(self) -> None:
        """Остановить и ДОЖДАТЬСЯ фоновую задачу: иначе её сессия БД может остаться открытой, когда пул соединений
        уже закрывается (engine.dispose), и остановка сервиса зависнет."""
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
            self.task = None


def idempotent_handler(sessionmaker: async_sessionmaker, inbox_model, fn) -> Handler:
    """Оборачивает обработчик fn(session, event): событие обрабатывается ровно один раз — отметка в
    processed_events пишется в той же транзакции, что и изменения, сделанные обработчиком."""
    async def handler(event: Event) -> None:
        async with sessionmaker() as s:
            if await s.get(inbox_model, event["event_id"]):
                log.info("duplicate event skipped", extra={"event_id": event["event_id"]})
                return
            await fn(s, event)
            s.add(inbox_model(event_id=event["event_id"], type=event["type"]))
            try:
                await s.commit()
            except IntegrityError:
                await s.rollback()
                if await s.get(inbox_model, event["event_id"]):
                    return                    # это же событие уже обработал параллельный потребитель
                # конфликт с ДРУГИМ событием (например, booking.created и booking.cancelled одновременно вставляют
                # платёж по одной брони): изменения откатились, поэтому бросаем ошибку — шина повторит
                # событие, и при повторе обработчик увидит уже сохранённые данные
                raise
    return handler
