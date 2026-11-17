import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BookingIn(BaseModel):
    restaurant_id: uuid.UUID
    starts_at: datetime = Field(description="Местное время ресторана, шаг 30 минут", examples=["2026-12-24T19:00:00"])
    guests: int = Field(ge=1, le=30)
    comment: str | None = Field(default=None, max_length=300, examples=["день рождения, нужен торт"])


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    user_id: uuid.UUID
    status: str
    restaurant_id: uuid.UUID
    restaurant_name: str
    table_code: str
    guests: int
    starts_at: datetime
    ends_at: datetime
    guest_name: str
    phone: str
    comment: str
    deposit: Decimal
    currency: str
    cancel_reason: str | None
    created_at: datetime
    updated_at: datetime


class StatusIn(BaseModel):
    status: Literal["seated", "completed"]
