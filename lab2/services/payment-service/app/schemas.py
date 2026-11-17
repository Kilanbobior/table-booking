import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PayIn(BaseModel):
    card_token: Literal["tok_visa", "tok_mastercard", "tok_declined", "tok_insufficient_funds", "tok_timeout"] = Field(
        description="Тестовый токен карты: tok_visa — успех, tok_declined — отказ, tok_timeout — провайдер не отвечает")


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    booking_id: uuid.UUID
    user_id: uuid.UUID
    amount: Decimal
    currency: str
    status: str
    method: str | None
    provider_ref: str | None
    failure_reason: str | None
    created_at: datetime
    paid_at: datetime | None
