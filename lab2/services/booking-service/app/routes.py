"""Booking Service: бронирование столика и жизненный цикл брони.

Создание (POST /api/bookings) — пример синхронного взаимодействия и компенсации:
  1. user-service       GET  /internal/users/{id}   → имя, email и телефон гостя
  2. restaurant-service POST /internal/holds        → подбор свободного столика и его удержание, сумма депозита
  3. сохранить бронь + событие booking.created (outbox, одна транзакция)
  если шаг 3 упал — restaurant-service POST /internal/holds/{id}/release (компенсация)
Дальше — асинхронно: payment-service создаёт платёж депозита, notification-service пишет письмо."""
import logging
import uuid
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking
from app.schemas import BookingIn, BookingOut, StatusIn
from booking_common.db import get_session
from booking_common.errors import AppError, BadRequest, Conflict, NotFound
from booking_common.security import Principal, current_user, ensure_owner_or_admin, require_admin, require_internal

log = logging.getLogger("bookings")
router = APIRouter(prefix="/api/bookings", tags=["bookings"])
internal = APIRouter(prefix="/internal/bookings", tags=["internal"], dependencies=[Depends(require_internal)])

TRANSITIONS = {"seated": {"confirmed"}, "completed": {"seated"}}


def booking_event(b: Booking, **extra) -> dict:
    return {"booking_id": str(b.id), "user_id": str(b.user_id), "email": b.email, "status": b.status,
            "restaurant_id": str(b.restaurant_id), "restaurant_name": b.restaurant_name, "table_code": b.table_code,
            "guests": b.guests, "starts_at": b.starts_at.isoformat(timespec="minutes"),
            "deposit": str(b.deposit), "currency": b.currency, **extra}


@router.post("", response_model=BookingOut, status_code=201, summary="Забронировать столик",
             responses={400: {"description": "Нет телефона / неверное время"},
                        404: {"description": "Ресторан не найден"}, 409: {"description": "Нет свободных столиков"},
                        503: {"description": "Зависимый сервис недоступен"}})
async def create_booking(body: BookingIn, request: Request, user: Principal = Depends(current_user),
                         session: AsyncSession = Depends(get_session)):
    st = request.app.state
    booking_id = uuid.uuid4()
    try:
        profile = await st.users.get(f"/internal/users/{user.user_id}")
    except AppError as e:
        if e.status_code == 404:
            raise Conflict("Your profile is not ready yet, retry in a second", code="profile_not_ready")
        raise
    if not profile.get("phone"):
        raise BadRequest("Add a phone number first so the restaurant can reach you: PATCH /api/users/me",
                         code="phone_required")

    hold = await st.restaurants.post("/internal/holds", json={
        "booking_id": str(booking_id), "restaurant_id": str(body.restaurant_id),
        "starts_at": body.starts_at.replace(tzinfo=None).isoformat(), "guests": body.guests})
    try:
        b = Booking(id=booking_id, user_id=uuid.UUID(user.user_id), email=profile["email"],
                    guest_name=profile["full_name"], phone=profile["phone"],
                    restaurant_id=uuid.UUID(hold["restaurant_id"]), restaurant_name=hold["restaurant_name"],
                    table_id=uuid.UUID(hold["table_id"]), table_code=hold["table_code"], guests=hold["guests"],
                    starts_at=datetime.fromisoformat(hold["starts_at"]), ends_at=datetime.fromisoformat(hold["ends_at"]),
                    comment=body.comment or profile.get("preferences") or "",
                    deposit=Decimal(str(hold["deposit"])), currency=hold["currency"])
        session.add(b)
        st.outbox.add(session, "booking.created", booking_event(b, full_name=profile["full_name"]))
        await session.commit()
    except Exception:
        log.exception("booking save failed, releasing table", extra={"booking_id": str(booking_id)})
        await session.rollback()
        try:
            await st.restaurants.post(f"/internal/holds/{booking_id}/release")
        except AppError:
            log.error("compensation failed; table stays held until booking.cancelled",
                      extra={"booking_id": str(booking_id)})
        raise
    log.info("booking created", extra={"booking_id": str(booking_id), "table": b.table_code})
    return await session.get(Booking, booking_id)


@router.get("", response_model=list[BookingOut], summary="Мои брони (admin: all=true — все)")
async def list_bookings(user: Principal = Depends(current_user), session: AsyncSession = Depends(get_session),
                        status: str | None = Query(None), all: bool = Query(False, description="только для admin"),
                        restaurant_id: uuid.UUID | None = Query(None),
                        limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    q = select(Booking)
    if not (all and user.is_admin):
        q = q.where(Booking.user_id == uuid.UUID(user.user_id))
    if status:
        q = q.where(Booking.status == status)
    if restaurant_id:
        q = q.where(Booking.restaurant_id == restaurant_id)
    q = q.order_by(Booking.starts_at.desc()).limit(limit).offset(offset)
    return (await session.execute(q)).scalars().all()


async def _booking(session: AsyncSession, booking_id: uuid.UUID) -> Booking:
    b = await session.get(Booking, booking_id)
    if not b:
        raise NotFound("Booking not found", code="booking_not_found")
    return b


@router.get("/{booking_id}", response_model=BookingOut, summary="Бронь (своя или admin)")
async def get_booking(booking_id: uuid.UUID, user: Principal = Depends(current_user),
                      session: AsyncSession = Depends(get_session)):
    b = await _booking(session, booking_id)
    ensure_owner_or_admin(user, str(b.user_id))
    return b


@router.post("/{booking_id}/cancel", response_model=BookingOut, summary="Отменить бронь до оплаты депозита")
async def cancel_booking(booking_id: uuid.UUID, request: Request, user: Principal = Depends(current_user),
                         session: AsyncSession = Depends(get_session)):
    b = await _booking(session, booking_id)
    ensure_owner_or_admin(user, str(b.user_id))
    if b.status != "pending_deposit":
        raise Conflict(f"Booking in status '{b.status}' cannot be cancelled", code="invalid_status")
    b.status, b.cancel_reason = "cancelled", "customer"
    request.app.state.outbox.add(session, "booking.cancelled", booking_event(b, reason="customer"))
    await session.commit()
    return b


@router.patch("/{booking_id}/status", response_model=BookingOut, summary="Гость пришёл / визит завершён (admin)")
async def set_status(booking_id: uuid.UUID, body: StatusIn, request: Request, _: Principal = Depends(require_admin),
                     session: AsyncSession = Depends(get_session)):
    b = await _booking(session, booking_id)
    if b.status not in TRANSITIONS[body.status]:
        raise Conflict(f"Cannot change status from '{b.status}' to '{body.status}'", code="invalid_status")
    b.status = body.status
    request.app.state.outbox.add(session, f"booking.{body.status}", booking_event(b))
    await session.commit()
    return b


@internal.get("/{booking_id}", response_model=BookingOut, summary="Бронь для других сервисов (payment-service)")
async def internal_get(booking_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    return await _booking(session, booking_id)
