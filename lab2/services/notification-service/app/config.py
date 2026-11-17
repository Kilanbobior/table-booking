from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "notification-service"
    database_url: str = "sqlite+aiosqlite:///./notifications.db"
    smtp_host: str = ""                  # пусто — письма только пишутся в лог и БД (локальный запуск)
    smtp_port: int = 1025
    smtp_timeout: float = 5.0
    mail_from: str = "TableBook <no-reply@booking.example>"


settings = Settings()
