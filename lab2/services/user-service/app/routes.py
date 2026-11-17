"""User Service: профили гостей (имя, телефон для связи с рестораном, город, пожелания)."""
import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Profile
from app.schemas import ProfileOut, ProfileUpdate
from booking_common.db import get_session
from booking_common.errors import NotFound
from booking_common.security import Principal, current_user, ensure_owner_or_admin, require_admin, require_internal

router = APIRouter(prefix="/api/users", tags=["users"])
internal = APIRouter(prefix="/internal/users", tags=["internal"], dependencies=[Depends(require_internal)])


async def _get(session: AsyncSession, user_id) -> Profile:
    p = await session.get(Profile, uuid.UUID(str(user_id)))
    if not p:
        # профиль создаётся асинхронно по событию user.registered — сразу после регистрации его может ещё не быть
        raise NotFound("Profile not found (if you have just registered, retry in a second)", code="profile_not_found")
    return p


@router.get("/me", response_model=ProfileOut, summary="Мой профиль")
async def me(user: Principal = Depends(current_user), session: AsyncSession = Depends(get_session)):
    return await _get(session, user.user_id)


@router.patch("/me", response_model=ProfileOut, summary="Изменить профиль / телефон")
async def update_me(body: ProfileUpdate, request: Request, user: Principal = Depends(current_user),
                    session: AsyncSession = Depends(get_session)):
    p = await _get(session, user.user_id)
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(p, k, v)
    if "full_name" in data:
        request.app.state.outbox.add(session, "user.profile_updated",
                                     {"user_id": str(p.user_id), "email": p.email, "full_name": p.full_name})
    await session.commit()
    await session.refresh(p)
    return p


@router.get("/{user_id}", response_model=ProfileOut, summary="Профиль пользователя (свой или admin)")
async def get_user(user_id: uuid.UUID, user: Principal = Depends(current_user),
                   session: AsyncSession = Depends(get_session)):
    ensure_owner_or_admin(user, str(user_id))
    return await _get(session, user_id)


@router.get("", response_model=list[ProfileOut], summary="Все профили (admin)")
async def list_users(_: Principal = Depends(require_admin), session: AsyncSession = Depends(get_session),
                     limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    q = select(Profile).order_by(Profile.created_at).limit(limit).offset(offset)
    return (await session.execute(q)).scalars().all()


@internal.get("/{user_id}", response_model=ProfileOut, summary="Профиль для других сервисов (booking-service)")
async def internal_get(user_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    return await _get(session, user_id)
