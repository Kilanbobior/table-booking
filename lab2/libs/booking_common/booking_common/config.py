"""Конфигурация через переменные окружения (12-factor). Каждый сервис наследует BaseServiceSettings
и добавляет свои поля; значения задаются в docker-compose.yml / .env, в коде — только безопасные значения
по умолчанию для локального запуска."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseServiceSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    service_name: str = "service"
    log_level: str = "INFO"
    environment: str = "local"

    database_url: str = "sqlite+aiosqlite:///./local.db"
    db_connect_retries: int = 30              # сколько раз ждать БД при старте (контейнер Postgres поднимается дольше)

    broker: str = "rabbitmq"                  # rabbitmq | redis | memory
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    redis_url: str = "redis://localhost:6379/0"
    broker_connect_retries: int = 30          # сколько раз ждать брокер при старте
    event_max_attempts: int = 3               # попыток обработать событие, потом — в dead-letter очередь

    auth_url: str = "http://localhost:8001"   # откуда брать публичный ключ для проверки JWT
    jwt_issuer: str = "booking-auth"
    jwt_audience: str = "booking"
    internal_token: str = "change-me-internal"  # секрет для /internal/* (вызовы сервис → сервис)

    http_timeout: float = 5.0
    http_retries: int = 2                     # повторы только для идемпотентных запросов (GET)
