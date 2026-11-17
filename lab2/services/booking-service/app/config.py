from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "booking-service"
    database_url: str = "sqlite+aiosqlite:///./bookings.db"
    user_service_url: str = "http://localhost:8002"
    restaurant_service_url: str = "http://localhost:8003"


settings = Settings()
