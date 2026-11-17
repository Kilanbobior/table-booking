import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def local_time(v: datetime) -> datetime:
    """Время брони — местное время ресторана; часовой пояс, если передан, отбрасываем, секунды обнуляем."""
    return v.replace(tzinfo=None, second=0, microsecond=0)


class TableIn(BaseModel):
    code: str = Field(min_length=1, max_length=16, examples=["T7"])
    seats: int = Field(ge=1, le=30)
    zone: Literal["hall", "terrace", "vip"] = "hall"


class TableUpdate(BaseModel):
    seats: int | None = Field(default=None, ge=1, le=30)
    zone: Literal["hall", "terrace", "vip"] | None = None
    is_active: bool | None = None


class TableOut(TableIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    is_active: bool


class RestaurantIn(BaseModel):
    slug: str = Field(min_length=1, max_length=60, pattern=r"^[a-z0-9-]+$", examples=["la-placinte"])
    name: str = Field(min_length=1, max_length=120)
    cuisine: str = Field(min_length=1, max_length=40, examples=["moldovan"])
    city: str = Field(min_length=1, max_length=64, examples=["Chisinau"])
    address: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=5000)
    open_hour: int = Field(default=12, ge=0, le=23)
    close_hour: int = Field(default=23, ge=1, le=24)
    deposit_per_guest: Decimal = Field(ge=0, max_digits=12, decimal_places=2, examples=["100.00"])


class RestaurantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=5000)
    open_hour: int | None = Field(default=None, ge=0, le=23)
    close_hour: int | None = Field(default=None, ge=1, le=24)
    deposit_per_guest: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    is_active: bool | None = None


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    slug: str
    name: str
    cuisine: str
    city: str
    address: str
    description: str
    open_hour: int
    close_hour: int
    deposit_per_guest: Decimal
    currency: str
    max_guests: int = 0
    is_active: bool
    updated_at: datetime


class RestaurantPage(BaseModel):
    items: list[RestaurantOut]
    total: int
    limit: int
    offset: int


class Slot(BaseModel):
    time: str = Field(examples=["19:00"])
    free_tables: int


class Availability(BaseModel):
    restaurant_id: uuid.UUID
    date: date
    guests: int
    slots: list[Slot]


class HoldIn(BaseModel):
    booking_id: uuid.UUID
    restaurant_id: uuid.UUID
    starts_at: datetime
    guests: int = Field(ge=1, le=30)

    _local = field_validator("starts_at")(local_time)


class HoldOut(BaseModel):
    booking_id: uuid.UUID
    restaurant_id: uuid.UUID
    restaurant_name: str
    table_id: uuid.UUID
    table_code: str
    seats: int
    zone: str
    starts_at: datetime
    ends_at: datetime
    guests: int
    deposit: Decimal
    currency: str
