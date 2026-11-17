"""Restaurant Service: каталог ресторанов (публичный), свободные слоты, управление (admin),
удержание столиков под брони (internal, вызывает booking-service)."""
import logging
import uuid
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Hold, Restaurant, Table
from app.schemas import (Availability, HoldIn, HoldOut, RestaurantIn, RestaurantOut, RestaurantPage, RestaurantUpdate,
                         TableIn, TableOut, TableUpdate)
from booking_common.db import get_session
from booking_common.errors import BadRequest, Conflict, NotFound
from booking_common.security import Principal, require_admin, require_internal

log = logging.getLogger("restaurants")
router = APIRouter(prefix="/api", tags=["restaurants"])
admin = APIRouter(prefix="/api", tags=["restaurants admin"])
internal = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(require_internal)])

ACTIVE = ("held", "confirmed")          # статусы удержания, при которых столик занят


# ── публичный каталог ───────────────────────────────────────────────────────────────────────────────
@router.get("/restaurants", response_model=RestaurantPage, summary="Рестораны: поиск, фильтры, пагинация")
async def list_restaurants(session: AsyncSession = Depends(get_session),
                           search: str | None = Query(None, max_length=100, description="по названию и описанию"),
                           cuisine: str | None = Query(None, description="кухня, напр. italian"),
                           city: str | None = Query(None, max_length=64),
                           guests: int | None = Query(None, ge=1, le=30, description="есть столик на столько гостей"),
                           limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    q = select(Restaurant).where(Restaurant.is_active.is_(True))
    if search:
        like = f"%{search.lower()}%"
        q = q.where(or_(func.lower(Restaurant.name).like(like), func.lower(Restaurant.description).like(like)))
    if cuisine:
        q = q.where(Restaurant.cuisine == cuisine.lower())
    if city:
        q = q.where(func.lower(Restaurant.city) == city.lower())
    if guests:
        q = q.where(Restaurant.id.in_(select(Table.restaurant_id).where(Table.is_active.is_(True),
                                                                        Table.seats >= guests)))
    total = await session.scalar(select(func.count()).select_from(q.subquery()))
    items = (await session.execute(q.order_by(Restaurant.name).limit(limit).offset(offset))).scalars().all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


async def _restaurant(session: AsyncSession, rid: uuid.UUID, active_only: bool = True) -> Restaurant:
    r = await session.get(Restaurant, rid)
    if not r or (active_only and not r.is_active):
        raise NotFound("Restaurant not found", code="restaurant_not_found")
    return r


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantOut, summary="Карточка ресторана")
async def get_restaurant(restaurant_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    return await _restaurant(session, restaurant_id)


@router.get("/restaurants/{restaurant_id}/tables", response_model=list[TableOut], summary="Столики ресторана")
async def list_tables(restaurant_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    r = await _restaurant(session, restaurant_id)
    return [t for t in r.tables if t.is_active]


@router.get("/cuisines", response_model=list[str], summary="Кухни (для фильтра)")
async def list_cuisines(session: AsyncSession = Depends(get_session)):
    q = select(Restaurant.cuisine).where(Restaurant.is_active.is_(True)).distinct().order_by(Restaurant.cuisine)
    return (await session.execute(q)).scalars().all()


def _overlaps(start: datetime, end: datetime):
    return (Hold.status.in_(ACTIVE), Hold.starts_at < end, Hold.ends_at > start)


@router.get("/restaurants/{restaurant_id}/availability", response_model=Availability,
            summary="Свободное время на дату: сколько подходящих столиков свободно в каждом слоте")
async def availability(restaurant_id: uuid.UUID, request: Request, session: AsyncSession = Depends(get_session),
                       date_: date = Query(..., alias="date", examples=["2026-12-24"]),
                       guests: int = Query(2, ge=1, le=30)):
    st = request.app.state.settings
    r = await _restaurant(session, restaurant_id)
    duration, step = timedelta(minutes=st.booking_duration_min), timedelta(minutes=st.slot_step_min)
    tables = [t.id for t in r.tables if t.is_active and t.seats >= guests]
    day_start = datetime.combine(date_, time(r.open_hour))
    day_end = datetime.combine(date_, time(0)) + timedelta(hours=r.close_hour)
    holds = (await session.execute(select(Hold).where(Hold.table_id.in_(tables), *_overlaps(day_start, day_end))
                                   )).scalars().all() if tables else []
    now, slots, t = datetime.now(), [], day_start
    while t + duration <= day_end:
        if t > now:
            busy = {h.table_id for h in holds if h.starts_at < t + duration and h.ends_at > t}
            slots.append({"time": t.strftime("%H:%M"), "free_tables": len(set(tables) - busy)})
        t += step
    return {"restaurant_id": r.id, "date": date_, "guests": guests, "slots": slots}


# ── администрирование ───────────────────────────────────────────────────────────────────────────────
async def _fresh(session: AsyncSession, rid: uuid.UUID) -> Restaurant:
    """Перечитать ресторан вместе со столиками после изменения (для ответа)."""
    q = select(Restaurant).where(Restaurant.id == rid).execution_options(populate_existing=True)
    return (await session.execute(q)).scalar_one()


@admin.post("/restaurants", response_model=RestaurantOut, status_code=201, summary="Добавить ресторан (admin)")
async def create_restaurant(body: RestaurantIn, request: Request, _: Principal = Depends(require_admin),
                            session: AsyncSession = Depends(get_session)):
    if body.open_hour >= body.close_hour:
        raise BadRequest("open_hour must be < close_hour", code="invalid_hours")
    if await session.scalar(select(Restaurant.id).where(Restaurant.slug == body.slug)):
        raise Conflict("Slug already exists", code="slug_taken")
    r = Restaurant(**body.model_dump() | {"cuisine": body.cuisine.lower()},
                   currency=request.app.state.settings.currency)
    session.add(r)
    await session.commit()
    return await _fresh(session, r.id)


@admin.patch("/restaurants/{restaurant_id}", response_model=RestaurantOut, summary="Изменить ресторан (admin)")
async def update_restaurant(restaurant_id: uuid.UUID, body: RestaurantUpdate, request: Request,
                            _: Principal = Depends(require_admin), session: AsyncSession = Depends(get_session)):
    r = await _restaurant(session, restaurant_id, active_only=False)
    data = body.model_dump(exclude_unset=True)
    if data.get("open_hour", r.open_hour) >= data.get("close_hour", r.close_hour):
        raise BadRequest("open_hour must be < close_hour", code="invalid_hours")
    old = r.deposit_per_guest
    for k, v in data.items():
        setattr(r, k, v)
    if "deposit_per_guest" in data and data["deposit_per_guest"] != old:
        request.app.state.outbox.add(session, "restaurant.deposit_changed", {
            "restaurant_id": str(r.id), "old_deposit": str(old), "new_deposit": str(r.deposit_per_guest)})
    await session.commit()
    return await _fresh(session, r.id)


@admin.delete("/restaurants/{restaurant_id}", status_code=204, summary="Скрыть ресторан (admin, мягкое удаление)")
async def delete_restaurant(restaurant_id: uuid.UUID, _: Principal = Depends(require_admin),
                            session: AsyncSession = Depends(get_session)):
    r = await _restaurant(session, restaurant_id, active_only=False)
    r.is_active = False                    # брони ссылаются на ресторан — физически не удаляем
    await session.commit()
    return Response(status_code=204)


@admin.post("/restaurants/{restaurant_id}/tables", response_model=TableOut, status_code=201,
            summary="Добавить столик (admin)")
async def create_table(restaurant_id: uuid.UUID, body: TableIn, _: Principal = Depends(require_admin),
                       session: AsyncSession = Depends(get_session)):
    r = await _restaurant(session, restaurant_id, active_only=False)
    if any(t.code == body.code for t in r.tables):
        raise Conflict("Table code already exists in this restaurant", code="table_code_taken")
    t = Table(restaurant_id=r.id, **body.model_dump())
    session.add(t)
    await session.commit()
    return t


@admin.patch("/restaurants/{restaurant_id}/tables/{table_id}", response_model=TableOut,
             summary="Изменить / убрать столик (admin)")
async def update_table(restaurant_id: uuid.UUID, table_id: uuid.UUID, body: TableUpdate,
                       _: Principal = Depends(require_admin), session: AsyncSession = Depends(get_session)):
    t = await session.get(Table, table_id)
    if not t or t.restaurant_id != restaurant_id:
        raise NotFound("Table not found", code="table_not_found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(t, k, v)
    await session.commit()
    return t


# ── удержание столиков (вызывает booking-service) ───────────────────────────────────────────────────
async def _hold_view(session: AsyncSession, h: Hold) -> dict:
    t = await session.get(Table, h.table_id)
    r = await session.get(Restaurant, t.restaurant_id)
    return {"booking_id": h.booking_id, "restaurant_id": r.id, "restaurant_name": r.name, "table_id": t.id,
            "table_code": t.code, "seats": t.seats, "zone": t.zone, "starts_at": h.starts_at, "ends_at": h.ends_at,
            "guests": h.guests, "deposit": h.deposit, "currency": r.currency}


@internal.post("/holds", response_model=HoldOut, status_code=201,
               summary="Подобрать и удержать свободный столик под бронь")
async def hold(body: HoldIn, request: Request, session: AsyncSession = Depends(get_session)):
    st = request.app.state.settings
    existing = await session.scalar(select(Hold).where(Hold.booking_id == body.booking_id))
    if existing:                                        # повторный вызов (retry) — тот же результат
        return await _hold_view(session, existing)
    # блокируем строку ресторана (SELECT … FOR UPDATE): брони одного ресторана подбираются по очереди,
    # и два гостя не получат один столик на одно время
    r = await session.scalar(select(Restaurant).where(Restaurant.id == body.restaurant_id).with_for_update())
    if not r or not r.is_active:
        raise NotFound("Restaurant not found", code="restaurant_not_found")
    start = body.starts_at
    end = start + timedelta(minutes=st.booking_duration_min)
    now = datetime.now()
    if start <= now:
        raise BadRequest("Booking time is in the past", code="booking_in_past")
    if start > now + timedelta(days=st.max_days_ahead):
        raise BadRequest(f"Bookings are accepted at most {st.max_days_ahead} days ahead", code="too_far_ahead")
    if start.minute % st.slot_step_min:
        raise BadRequest(f"Time must be a multiple of {st.slot_step_min} minutes", code="invalid_time")
    closes = datetime.combine(start.date(), time(0)) + timedelta(hours=r.close_hour)
    if start.hour < r.open_hour or end > closes:
        raise BadRequest("Outside opening hours", code="outside_opening_hours",
                         details={"open_hour": r.open_hour, "close_hour": r.close_hour,
                                  "duration_min": st.booking_duration_min})
    busy = select(Hold.table_id).where(*_overlaps(start, end))
    table = await session.scalar(select(Table).where(Table.restaurant_id == r.id, Table.is_active.is_(True),
                                                     Table.seats >= body.guests, Table.id.not_in(busy))
                                 .order_by(Table.seats, Table.code).limit(1))     # самый маленький подходящий
    if table is None:
        fits = any(t.seats >= body.guests for t in r.tables if t.is_active)
        raise Conflict("No free table for this time" if fits else "No table for a party this size",
                       code="no_tables_available",
                       details={"guests": body.guests, "starts_at": start.isoformat(), "max_guests": r.max_guests})
    h = Hold(booking_id=body.booking_id, table_id=table.id, starts_at=start, ends_at=end, guests=body.guests,
             deposit=(r.deposit_per_guest * body.guests).quantize(Decimal("0.01")))
    session.add(h)
    await session.commit()
    log.info("table held", extra={"booking_id": str(body.booking_id), "table": table.code})
    return await _hold_view(session, h)


async def release_hold(session: AsyncSession, booking_id: uuid.UUID) -> int:
    rows = (await session.execute(select(Hold).where(Hold.booking_id == booking_id,
                                                     Hold.status.in_(ACTIVE)))).scalars().all()
    for h in rows:
        h.status = "released"
    return len(rows)


@internal.post("/holds/{booking_id}/release", summary="Освободить столик (компенсация)")
async def release(booking_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    n = await release_hold(session, booking_id)
    await session.commit()
    return {"booking_id": booking_id, "released": n}
