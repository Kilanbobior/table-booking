"""БД restaurant-service (restaurant_db): рестораны, столики и удержания столиков под брони.

Время в системе — местное время ресторана (без часового пояса): «19:00» значит 19:00 в зале."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Restaurant(Base):
    __tablename__ = "restaurants"
    __table_args__ = (CheckConstraint("deposit_per_guest >= 0", name="deposit_non_negative"),
                      CheckConstraint("open_hour >= 0 AND close_hour <= 24 AND open_hour < close_hour",
                                      name="valid_hours"))
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    cuisine: Mapped[str] = mapped_column(String(40), index=True)
    city: Mapped[str] = mapped_column(String(64), index=True)
    address: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    open_hour: Mapped[int] = mapped_column(Integer, default=12)
    close_hour: Mapped[int] = mapped_column(Integer, default=23)
    deposit_per_guest: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="MDL")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    tables: Mapped[list["Table"]] = relationship(lazy="selectin", order_by="Table.code")

    @property
    def max_guests(self) -> int:
        """Самая большая компания, которую ресторан может посадить за один столик."""
        return max((t.seats for t in self.tables if t.is_active), default=0)


class Table(Base):
    __tablename__ = "tables"
    __table_args__ = (CheckConstraint("seats > 0", name="seats_positive"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    restaurant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("restaurants.id"), index=True)
    code: Mapped[str] = mapped_column(String(16))                 # номер столика в зале: T1, V2…
    seats: Mapped[int] = mapped_column(Integer)
    zone: Mapped[str] = mapped_column(String(16), default="hall")  # hall | terrace | vip
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Hold(Base):
    """Столик, удержанный под бронь на интервал времени. held → confirmed (депозит оплачен) или released."""
    __tablename__ = "holds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    table_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tables.id"), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    guests: Mapped[int] = mapped_column(Integer)
    deposit: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(16), default="held")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
