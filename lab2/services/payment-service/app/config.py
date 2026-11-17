from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "payment-service"
    database_url: str = "sqlite+aiosqlite:///./payments.db"
    booking_service_url: str = "http://localhost:8004"
    provider_latency_ms: int = 300        # имитация задержки платёжного провайдера
    provider_timeout_s: float = 3.0       # сколько ждём провайдера
    max_amount: str = "100000.00"         # лимит одного платежа


settings = Settings()
