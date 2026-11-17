from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "restaurant-service"
    database_url: str = "sqlite+aiosqlite:///./restaurants.db"
    currency: str = "MDL"
    booking_duration_min: int = 120    # сколько длится одна бронь (столик занят на это время)
    slot_step_min: int = 30            # шаг времени в расписании свободных слотов
    max_days_ahead: int = 60           # насколько вперёд можно бронировать
    seed_catalog: bool = True          # заполнить демо-ресторанами при первом запуске


settings = Settings()
