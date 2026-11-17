"""Payment Service: оплата депозита за бронь через (имитируемого) внешнего провайдера."""
import asyncio
import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Payment
from app.schemas import PaymentOut, PayIn
from booking_common.db import get_session
from booking_common.errors import AppError, Conflict, NotFound, UpstreamError
from booking_common.security import Principal, current_user, ensure_owner_or_admin

log = logging.getLogger("payments")
router = APIRouter(prefix="/api/payments", tags=["payments"])


def payment_event(p: Payment, **extra) -> dict:
    return {"payment_id": str(p.id), "booking_id": str(p.booking_id), "user_id": str(p.user_id),
            "amount": str(p.amount), "currency": p.currency, "status": p.status, **extra}


async def get_or_create(request: Request, session: AsyncSession, booking_id: uuid.UUID) -> Payment:
    """Обычно платёж уже создан по событию booking.created. Если событие ещё не дошло (гость очень быстрый) —
    берём бронь у booking-service синхронно и создаём платёж сами."""
    p = await session.scalar(select(Payment).where(Payment.booking_id == booking_id))
    if p:
        return p
    try:
        booking = await request.app.state.bookings.get(f"/internal/bookings/{booking_id}")
    except AppError as e:
        if e.status_code == 404:
            raise NotFound("Booking not found", code="booking_not_found")
        raise
    if booking["status"] != "pending_deposit":
        raise Conflict(f"Booking is '{booking['status']}', nothing to pay", code="invalid_status")
    p = Payment(booking_id=booking_id, user_id=uuid.UUID(booking["user_id"]), amount=Decimal(str(booking["deposit"])),
                currency=booking["currency"])
    session.add(p)
    try:
        await session.commit()
    except IntegrityError:                     # событие пришло одновременно с запросом
        await session.rollback()
        p = await session.scalar(select(Payment).where(Payment.booking_id == booking_id))
    return p


@router.get("/{booking_id}", response_model=PaymentOut, summary="Депозит по брони")
async def get_payment(booking_id: uuid.UUID, request: Request, user: Principal = Depends(current_user),
                      session: AsyncSession = Depends(get_session)):
    p = await get_or_create(request, session, booking_id)
    ensure_owner_or_admin(user, str(p.user_id))
    return p


@router.post("/{booking_id}/pay", response_model=PaymentOut, summary="Оплатить депозит (тестовый токен карты)",
             responses={402: {"description": "Платёж отклонён"}, 409: {"description": "Уже оплачен / отменён"},
                        504: {"description": "Платёжный провайдер не ответил"}})
async def pay(booking_id: uuid.UUID, body: PayIn, request: Request, user: Principal = Depends(current_user),
              session: AsyncSession = Depends(get_session)):
    st = request.app.state
    p = await get_or_create(request, session, booking_id)
    ensure_owner_or_admin(user, str(p.user_id))
    if p.status != "pending":
        raise Conflict(f"Payment is already '{p.status}'", code="invalid_status")
    try:
        res = await asyncio.wait_for(st.provider.charge(body.card_token, p.amount, p.currency),
                                     timeout=st.settings.provider_timeout_s)
    except asyncio.TimeoutError:
        # платёж остаётся pending — можно повторить; бронь не отменяем
        log.warning("payment provider timeout", extra={"booking_id": str(booking_id)})
        raise UpstreamError("Payment provider did not respond, try again", status_code=504, code="provider_timeout")
    p.method = "card"
    if res.ok:
        p.status, p.provider_ref, p.paid_at = "succeeded", res.reference, datetime.now(timezone.utc)
        st.outbox.add(session, "payment.succeeded", payment_event(p))
    else:
        p.status, p.failure_reason = "failed", res.reason
        st.outbox.add(session, "payment.failed", payment_event(p, reason=res.reason))
    await session.commit()
    log.info("payment processed", extra={"booking_id": str(booking_id), "status": p.status})
    if not res.ok:
        raise AppError("Payment declined", status_code=402, code="payment_declined",
                       details={"reason": res.reason, "payment": PaymentOut.model_validate(p).model_dump(mode="json")})
    return p


@router.get("", response_model=list[PaymentOut], summary="Мои платежи (admin: все)")
async def list_payments(user: Principal = Depends(current_user), session: AsyncSession = Depends(get_session),
                        limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    q = select(Payment)
    if not user.is_admin:
        q = q.where(Payment.user_id == uuid.UUID(user.user_id))
    q = q.order_by(Payment.created_at.desc()).limit(limit).offset(offset)
    return (await session.execute(q)).scalars().all()
