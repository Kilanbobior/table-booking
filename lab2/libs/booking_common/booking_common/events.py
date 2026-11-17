"""Асинхронное взаимодействие: шина доменных событий.

Конверт события (одинаковый для всех):
    {"event_id": "…", "type": "booking.created", "occurred_at": "…", "producer": "booking-service",
     "request_id": "…", "data": {…}}

Реализации:
  RabbitMQBus     — основная (docker-compose). Topic exchange `tablebooking.events`; у каждого сервиса своя durable-очередь
                    `<service>.events`, привязанная к нужным типам событий (routing key = тип). Ручной ack;
                    при ошибке обработчика — повтор (до event_max_attempts), затем сообщение уходит
                    в dead-letter очередь `<service>.events.dlq` (видна в RabbitMQ UI).
  RedisStreamsBus — альтернативная (BROKER=redis): поток `tablebooking.events` + consumer group на сервис.
  InMemoryBus     — для unit-тестов.

Доставка «at least once»: событие может прийти повторно, поэтому потребители идемпотентны (см. outbox.py, inbox).
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any

from booking_common.context import get_request_id, request_id_var

log = logging.getLogger("events")

Event = dict[str, Any]
Handler = Callable[[Event], Awaitable[None]]
EXCHANGE = "tablebooking.events"
DLX = "tablebooking.events.dlx"


def make_event(type_: str, data: dict, producer: str) -> Event:
    return {"event_id": uuid.uuid4().hex, "type": type_, "occurred_at": datetime.now(timezone.utc).isoformat(),
            "producer": producer, "request_id": get_request_id(), "data": data}


async def _dispatch(event: Event, handler: Handler, service: str) -> None:
    request_id_var.set(event.get("request_id") or uuid.uuid4().hex)   # продолжаем трассировку исходного запроса
    log.info("event received", extra={"event_type": event["type"], "event_id": event["event_id"],
                                      "producer": event.get("producer")})
    await handler(event)


class EventBus:
    name = "base"

    async def start(self) -> None: ...
    async def close(self) -> None: ...
    async def publish(self, event: Event) -> None: raise NotImplementedError
    async def subscribe(self, service: str, types: list[str], handler: Handler) -> None: raise NotImplementedError
    async def ping(self) -> None: ...


class InMemoryBus(EventBus):
    name = "memory"

    def __init__(self):
        self.published: list[Event] = []
        self.subs: list[tuple[str, list[str], Handler]] = []

    async def publish(self, event: Event) -> None:
        self.published.append(event)
        for service, types, handler in self.subs:
            if event["type"] in types:
                await _dispatch(event, handler, service)

    async def subscribe(self, service: str, types: list[str], handler: Handler) -> None:
        self.subs.append((service, types, handler))

    def types(self) -> list[str]:
        return [e["type"] for e in self.published]


class RabbitMQBus(EventBus):
    name = "rabbitmq"

    def __init__(self, url: str, max_attempts: int = 3, retries: int = 30):
        self.url, self.max_attempts, self.retries = url, max_attempts, retries
        self.conn = self.channel = self.exchange = None

    async def start(self) -> None:
        import aio_pika
        for attempt in range(1, self.retries + 1):
            try:
                self.conn = await aio_pika.connect_robust(self.url, timeout=5)
                break
            except Exception as e:  # noqa: BLE001
                if attempt == self.retries:
                    raise
                log.warning("rabbitmq not ready (%s), retry %d/%d", type(e).__name__, attempt, self.retries)
                await asyncio.sleep(min(2.0, 0.2 * attempt))
        self.channel = await self.conn.channel(publisher_confirms=True)
        await self.channel.set_qos(prefetch_count=10)
        self.exchange = await self.channel.declare_exchange(EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True)
        await self.channel.declare_exchange(DLX, aio_pika.ExchangeType.DIRECT, durable=True)
        log.info("rabbitmq connected")

    async def close(self) -> None:
        if self.conn:
            await self.conn.close()

    async def ping(self) -> None:
        if not self.conn or self.conn.is_closed:
            raise ConnectionError("rabbitmq connection is closed")

    async def publish(self, event: Event) -> None:
        import aio_pika
        msg = aio_pika.Message(json.dumps(event, default=str).encode(), content_type="application/json",
                               delivery_mode=aio_pika.DeliveryMode.PERSISTENT, message_id=event["event_id"],
                               type=event["type"], headers={"request_id": event.get("request_id") or ""})
        # mandatory=False: событие без подписчиков (напр. restaurant.deposit_changed) — не ошибка
        await self.exchange.publish(msg, routing_key=event["type"], mandatory=False)

    async def subscribe(self, service: str, types: list[str], handler: Handler) -> None:
        import aio_pika
        qname = f"{service}.events"
        dlq = await self.channel.declare_queue(f"{qname}.dlq", durable=True)
        await dlq.bind(DLX, routing_key=qname)
        queue = await self.channel.declare_queue(qname, durable=True, arguments={
            "x-dead-letter-exchange": DLX, "x-dead-letter-routing-key": qname})
        for t in types:
            await queue.bind(self.exchange, routing_key=t)

        async def on_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
            attempt = int((message.headers or {}).get("x-attempt", 1))
            try:
                event = json.loads(message.body)
                await _dispatch(event, handler, service)
                await message.ack()
            except Exception:  # noqa: BLE001
                log.exception("event handler failed", extra={"attempt": attempt, "queue": qname})
                if attempt < self.max_attempts:
                    await asyncio.sleep(0.5 * attempt)                  # простой backoff
                    retry = aio_pika.Message(message.body, content_type=message.content_type,
                                             delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                                             message_id=message.message_id, type=message.type,
                                             headers={**(message.headers or {}), "x-attempt": attempt + 1})
                    await self.channel.default_exchange.publish(retry, routing_key=qname)
                    await message.ack()
                else:
                    log.error("event moved to dead-letter queue", extra={"queue": f"{qname}.dlq"})
                    await message.reject(requeue=False)                 # → DLX → <service>.events.dlq

        await queue.consume(on_message)
        log.info("subscribed", extra={"queue": qname, "event_types": types})


class RedisStreamsBus(EventBus):
    name = "redis"
    STREAM = "tablebooking.events"

    def __init__(self, url: str, max_attempts: int = 3):
        self.url, self.max_attempts = url, max_attempts
        self.redis = None
        self.tasks: list[asyncio.Task] = []

    async def start(self) -> None:
        import redis.asyncio as aioredis
        self.redis = aioredis.from_url(self.url, decode_responses=True)
        await self.redis.ping()
        log.info("redis streams connected")

    async def close(self) -> None:
        for t in self.tasks:
            t.cancel()
        if self.redis:
            await self.redis.aclose()

    async def ping(self) -> None:
        await self.redis.ping()

    async def publish(self, event: Event) -> None:
        await self.redis.xadd(self.STREAM, {"type": event["type"], "event": json.dumps(event, default=str)},
                              maxlen=100_000, approximate=True)

    async def subscribe(self, service: str, types: list[str], handler: Handler) -> None:
        from redis.exceptions import ResponseError
        group = f"{service}.events"
        try:
            await self.redis.xgroup_create(self.STREAM, group, id="0", mkstream=True)
        except ResponseError as e:
            if "BUSYGROUP" not in str(e):
                raise

        async def loop():
            consumer = f"{service}-{uuid.uuid4().hex[:6]}"
            while True:
                try:
                    resp = await self.redis.xreadgroup(group, consumer, {self.STREAM: ">"}, count=20, block=1000)
                except asyncio.CancelledError:
                    raise
                except Exception:  # noqa: BLE001
                    log.exception("redis read failed")
                    await asyncio.sleep(1)
                    continue
                for _, messages in resp or []:
                    for msg_id, fields in messages:
                        if fields.get("type") in types:
                            event = json.loads(fields["event"])
                            for attempt in range(1, self.max_attempts + 1):
                                try:
                                    await _dispatch(event, handler, service)
                                    break
                                except Exception:  # noqa: BLE001
                                    log.exception("event handler failed", extra={"attempt": attempt})
                                    if attempt == self.max_attempts:
                                        await self.redis.xadd(f"{self.STREAM}.dlq.{service}", fields)
                                    else:
                                        await asyncio.sleep(0.5 * attempt)
                        await self.redis.xack(self.STREAM, group, msg_id)

        self.tasks.append(asyncio.create_task(loop(), name=f"consumer-{group}"))
        log.info("subscribed", extra={"group": group, "event_types": types})


def create_bus(settings) -> EventBus:
    if settings.broker == "rabbitmq":
        return RabbitMQBus(settings.rabbitmq_url, settings.event_max_attempts, settings.broker_connect_retries)
    if settings.broker == "redis":
        return RedisStreamsBus(settings.redis_url, settings.event_max_attempts)
    if settings.broker == "memory":
        return InMemoryBus()
    raise ValueError(f"unknown broker {settings.broker!r}")
