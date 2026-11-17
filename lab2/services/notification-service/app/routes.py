"""Notification Service: история уведомлений пользователя."""
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Notification
from booking_common.db import get_session
from booking_common.security import Principal, current_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    channel: str
    type: str
    subject: str
    body: str
    status: str
    created_at: datetime


@router.get("", response_model=list[NotificationOut], summary="Мои уведомления (admin: all=true — все)")
async def list_notifications(user: Principal = Depends(current_user), session: AsyncSession = Depends(get_session),
                             all: bool = Query(False), type: str | None = Query(None, description="напр. booking.created"),
                             limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    q = select(Notification)
    if not (all and user.is_admin):
        q = q.where(Notification.user_id == uuid.UUID(user.user_id))
    if type:
        q = q.where(Notification.type == type)
    q = q.order_by(Notification.created_at.desc()).limit(limit).offset(offset)
    return (await session.execute(q)).scalars().all()
