"""Restaurant Service — рестораны, столики и свободное время.

Публикует: restaurant.deposit_changed
Подписки:  booking.cancelled → освободить столик;  booking.confirmed → удержание подтверждено (депозит оплачен)
БД:        restaurant_db (restaurants, tables, holds, outbox, processed_events)"""
import logging
import uuid
from decimal import Decimal

from fastapi import FastAPI
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.models import Base, Hold, Restaurant, Table
from app.routes import admin, internal, release_hold, router
from booking_common.app import ServiceSpec, create_service_app

log = logging.getLogger("restaurants")

# slug, название, кухня, адрес, описание, часы работы, депозит за гостя, столики (код, мест, зона)
DEMO = [
    ("casa-veche", "Casa Veche", "moldovan", "Stefan cel Mare 120", "Plăcinte, zeamă, mămăligă cu brânză.",
     (10, 23), "50.00", [("T1", 2, "hall"), ("T2", 2, "hall"), ("T3", 4, "hall"), ("T4", 4, "hall"),
                         ("T5", 6, "hall"), ("T6", 4, "terrace")]),
    ("trattoria-roma", "Trattoria Roma", "italian", "31 August 1989 45", "Паста ручной работы и пицца из печи.",
     (12, 23), "100.00", [("T1", 2, "hall"), ("T2", 2, "hall"), ("T3", 4, "hall"), ("T4", 8, "hall"),
                          ("T5", 4, "terrace")]),
    ("sakura-bar", "Sakura Bar", "japanese", "Bulevardul Dacia 27", "Суши, рамен и омакасе у стойки.",
     (12, 22), "150.00", [("B1", 2, "hall"), ("B2", 2, "hall"), ("T1", 4, "hall"), ("V1", 6, "vip")]),
    ("nistru-steakhouse", "Nistru Steakhouse", "steak", "Ismail 88", "Стейки dry-aged и винная карта.",
     (13, 24), "200.00", [("T1", 2, "hall"), ("T2", 4, "hall"), ("T3", 4, "hall"), ("V1", 10, "vip")]),
    ("chefs-table", "Chef's Table", "author", "Pușkin 22", "Один стол на четверых, сет из 9 подач от шефа.",
     (18, 23), "500.00", [("C1", 4, "vip")]),
]


async def seed(app: FastAPI) -> None:
    if not settings.seed_catalog:
        return
    async with app.state.sessionmaker() as s:
        if await s.scalar(select(func.count()).select_from(Restaurant)):
            return
        try:                                  # рестораны может параллельно заполнять соседняя реплика
            for slug, name, cuisine, addr, desc, (o, c), dep, tables in DEMO:
                r = Restaurant(slug=slug, name=name, cuisine=cuisine, city="Chisinau", address=addr, description=desc,
                               open_hour=o, close_hour=c, deposit_per_guest=Decimal(dep), currency=settings.currency)
                s.add(r)
                await s.flush()
                for code, seats, zone in tables:
                    s.add(Table(restaurant_id=r.id, code=code, seats=seats, zone=zone))
            await s.commit()
            log.info("demo restaurants seeded")
        except IntegrityError:
            await s.rollback()


async def on_booking_cancelled(session, event, app) -> None:
    n = await release_hold(session, uuid.UUID(event["data"]["booking_id"]))
    log.info("table released", extra={"booking_id": event["data"]["booking_id"], "holds": n})


async def on_booking_confirmed(session, event, app) -> None:
    await session.execute(update(Hold).where(Hold.booking_id == uuid.UUID(event["data"]["booking_id"]),
                                             Hold.status == "held").values(status="confirmed"))


def build(bus=None) -> FastAPI:
    app = create_service_app(ServiceSpec(
        settings=settings, title="Restaurant Service",
        description="Рестораны, столики, свободное время и удержание столиков под брони.",
        base=Base, on_startup=seed, bus=bus,
        subscriptions={"booking.cancelled": on_booking_cancelled, "booking.confirmed": on_booking_confirmed}))
    for r in (router, admin, internal):
        app.include_router(r)
    return app


app = build()
