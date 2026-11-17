"""Notification Service — письма гостям о бронях. Только потребитель событий:
ни один сервис не вызывает его синхронно, поэтому его падение не ломает бронирование.

Подписки: user.registered, user.profile_updated, booking.created, booking.confirmed, booking.cancelled,
          booking.seated, booking.completed, payment.failed
БД:       notification_db (recipients, notifications, processed_events)"""
import logging
import uuid

from fastapi import FastAPI

from app.config import settings
from app.mailer import Mailer
from app.models import Base, Notification, Recipient
from app.routes import router
from app.templates import render
from booking_common.app import ServiceSpec, create_service_app

log = logging.getLogger("notifications")


async def startup(app: FastAPI) -> None:
    s = app.state.settings
    app.state.mailer = Mailer(s.smtp_host, s.smtp_port, s.mail_from, s.smtp_timeout)


async def upsert_recipient(session, event, app) -> None:
    d = event["data"]
    uid = uuid.UUID(d["user_id"])
    r = await session.get(Recipient, uid)
    if r:
        r.email, r.full_name = d["email"], d["full_name"]
    else:
        session.add(Recipient(user_id=uid, email=d["email"], full_name=d["full_name"]))


async def notify(session, event, app) -> None:
    d = event["data"]
    uid = uuid.UUID(d["user_id"])
    rec = await session.get(Recipient, uid)
    email = d.get("email") or (rec.email if rec else None)
    name = (rec.full_name if rec else None) or d.get("full_name") or "гость"
    if not email:
        log.warning("no email for user, notification skipped", extra={"target_user": d["user_id"]})
        return
    msg = render(event["type"], d, name)
    if not msg:
        return
    subject, body = msg
    status = await app.state.mailer.send(email, subject, body)
    session.add(Notification(user_id=uid, email=email, type=event["type"], subject=subject, body=body,
                             status=status, event_id=event["event_id"]))


async def on_user_registered(session, event, app) -> None:
    await upsert_recipient(session, event, app)
    await session.flush()
    await notify(session, event, app)


def build(bus=None) -> FastAPI:
    subs = {"user.registered": on_user_registered, "user.profile_updated": upsert_recipient}
    for t in ("booking.created", "booking.confirmed", "booking.cancelled", "booking.seated", "booking.completed",
              "payment.failed"):
        subs[t] = notify
    app = create_service_app(ServiceSpec(
        settings=settings, title="Notification Service",
        description="Email-уведомления о регистрации, бронях и депозитах (асинхронно, по событиям RabbitMQ).",
        base=Base, on_startup=startup, bus=bus, subscriptions=subs))
    app.include_router(router)
    return app


app = build()
