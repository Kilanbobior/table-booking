from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "auth-service"
    database_url: str = "sqlite+aiosqlite:///./auth.db"
    access_token_ttl_min: int = 15
    refresh_token_ttl_days: int = 7
    password_min_length: int = 8
    admin_email: str = "admin@example.com"      # администратор создаётся при первом запуске
    admin_password: str = "Admin123!"
    admin_name: str = "TableBook Admin"


settings = Settings()
