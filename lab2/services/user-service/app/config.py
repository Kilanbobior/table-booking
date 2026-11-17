from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "user-service"
    database_url: str = "sqlite+aiosqlite:///./users.db"


settings = Settings()
