"""Booking Service — брони столиков и их жизненный цикл:
pending_deposit → confirmed → seated → completed;  pending_deposit → cancelled (гость / депозит не прошёл).

Публикует: booking.created, booking.confirmed, booking.cancelled, booking.seated, booking.completed
Подписки:  payment.succeeded → confirmed;  payment.failed → cancelled
Вызывает:  user-service (имя, телефон), restaurant-service (подбор и удержание столика) — REST
БД:        booking_db (bookings, outbox, processed_events)"""
import logging
import uuid

from fastapi import FastAPI

from app.config import settings
from app.models import Base, Booking
from app.routes import booking_event, internal, router
from booking_common.app import ServiceSpec, create_service_app
from booking_common.http import ServiceClient

log = logging.getLogger("bookings")


async def startup(app: FastAPI) -> None:
    s = app.state.settings
    app.state.users = ServiceClient("user-service", s.user_service_url, s.internal_token, s.http_timeout, s.http_retries)
    app.state.restaurants = ServiceClient("restaurant-service", s.restaurant_service_url, s.internal_token,
                                          s.http_timeout, s.http_retries)
    app.state.ready_checks["user-service"] = lambda: app.state.users.get("/health")
    app.state.ready_checks["restaurant-service"] = lambda: app.state.restaurants.get("/health")


async def shutdown(app: FastAPI) -> None:
    await app.state.users.close()
    await app.state.restaurants.close()


async def on_payment_succeeded(session, event, app) -> None:
    b = await session.get(Booking, uuid.UUID(event["data"]["booking_id"]))
    if b and b.status == "pending_deposit":
        b.status = "confirmed"
        app.state.outbox.add(session, "booking.confirmed", booking_event(b, payment_id=event["data"]["payment_id"]))
        log.info("booking confirmed", extra={"booking_id": str(b.id)})


async def on_payment_failed(session, event, app) -> None:
    b = await session.get(Booking, uuid.UUID(event["data"]["booking_id"]))
    if b and b.status == "pending_deposit":
        b.status, b.cancel_reason = "cancelled", "payment_failed"
        app.state.outbox.add(session, "booking.cancelled", booking_event(
            b, reason="payment_failed", detail=event["data"].get("reason")))
        log.info("booking cancelled after failed deposit", extra={"booking_id": str(b.id)})


def build(bus=None) -> FastAPI:
    app = create_service_app(ServiceSpec(
        settings=settings, title="Booking Service", description="Бронирование столиков: создание, статусы, отмена.",
        base=Base, on_startup=startup, on_shutdown=shutdown, bus=bus,
        subscriptions={"payment.succeeded": on_payment_succeeded, "payment.failed": on_payment_failed}))
    app.include_router(router)
    app.include_router(internal)
    return app


app = build()
