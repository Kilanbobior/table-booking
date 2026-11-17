"""Payment Service — депозиты по броням.

Публикует: payment.succeeded, payment.failed
Подписки:  booking.created → создать платёж (pending);  booking.cancelled → отменить неоплаченный платёж
Вызывает:  booking-service (если событие ещё не дошло) — REST;  внешний провайдер (имитация)
БД:        payment_db (payments, outbox, processed_events)"""
import logging
import uuid
from decimal import Decimal

from fastapi import FastAPI
from sqlalchemy import select

from app.config import settings
from app.models import Base, Payment
from app.provider import FakeProvider
from app.routes import router
from booking_common.app import ServiceSpec, create_service_app
from booking_common.http import ServiceClient

log = logging.getLogger("payments")


async def startup(app: FastAPI) -> None:
    s = app.state.settings
    app.state.bookings = ServiceClient("booking-service", s.booking_service_url, s.internal_token, s.http_timeout,
                                     s.http_retries)
    app.state.provider = FakeProvider(s.provider_latency_ms, Decimal(s.max_amount))


async def shutdown(app: FastAPI) -> None:
    await app.state.bookings.close()


async def on_booking_created(session, event, app) -> None:
    d = event["data"]
    bid = uuid.UUID(d["booking_id"])
    if not await session.scalar(select(Payment.id).where(Payment.booking_id == bid)):
        session.add(Payment(booking_id=bid, user_id=uuid.UUID(d["user_id"]), amount=Decimal(d["deposit"]),
                            currency=d["currency"]))
        log.info("payment created", extra={"booking_id": d["booking_id"]})


async def on_booking_cancelled(session, event, app) -> None:
    d = event["data"]
    p = await session.scalar(select(Payment).where(Payment.booking_id == uuid.UUID(d["booking_id"])))
    if p is None:
        # события из одной очереди могут обрабатываться параллельно, и booking.cancelled иногда приходит раньше
        # booking.created. Записываем платёж сразу отменённым — тогда опоздавший booking.created его не «оживит».
        session.add(Payment(booking_id=uuid.UUID(d["booking_id"]), user_id=uuid.UUID(d["user_id"]),
                            amount=Decimal(d["deposit"]), currency=d["currency"], status="cancelled"))
        log.info("payment created as cancelled (booking.cancelled arrived first)", extra={"booking_id": d["booking_id"]})
    elif p.status == "pending":
        p.status = "cancelled"


def build(bus=None) -> FastAPI:
    app = create_service_app(ServiceSpec(
        settings=settings, title="Payment Service",
        description="Оплата депозита за бронь через платёжного провайдера (тестовый режим: токены tok_visa, tok_declined, …).",
        base=Base, on_startup=startup, on_shutdown=shutdown, bus=bus,
        subscriptions={"booking.created": on_booking_created, "booking.cancelled": on_booking_cancelled}))
    app.include_router(router)
    return app


app = build()
