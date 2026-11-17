"""User Service — профили гостей.

Публикует: user.profile_updated
Подписки:  user.registered → создать профиль
БД:        user_db (profiles, outbox, processed_events)"""
import logging
import uuid

from fastapi import FastAPI

from app.config import settings
from app.models import Base, Profile
from app.routes import internal, router
from booking_common.app import ServiceSpec, create_service_app

log = logging.getLogger("users")


async def on_user_registered(session, event, app) -> None:
    d = event["data"]
    uid = uuid.UUID(d["user_id"])
    if await session.get(Profile, uid) is None:
        session.add(Profile(user_id=uid, email=d["email"], full_name=d["full_name"]))
        log.info("profile created", extra={"profile_id": d["user_id"]})


def build(bus=None) -> FastAPI:
    app = create_service_app(ServiceSpec(
        settings=settings, title="User Service", description="Профили гостей: имя, телефон, город, пожелания.",
        base=Base, subscriptions={"user.registered": on_user_registered}, bus=bus))
    app.include_router(router)
    app.include_router(internal)
    return app


app = build()
