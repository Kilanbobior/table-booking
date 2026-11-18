from booking_common.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "api-gateway"
    auth_service_url: str = "http://localhost:8001"
    user_service_url: str = "http://localhost:8002"
    restaurant_service_url: str = "http://localhost:8003"
    booking_service_url: str = "http://localhost:8004"
    payment_service_url: str = "http://localhost:8005"
    notification_service_url: str = "http://localhost:8006"
    upstream_timeout: float = 10.0
    rate_limit_per_minute: int = 120          # на пользователя (по токену) или IP
    auth_rate_limit_per_minute: int = 10      # вход/регистрация — на IP, защита от перебора паролей
    rate_limit_enabled: bool = True
    cors_origins: str = "*"

    @property
    def services(self) -> dict[str, str]:
        return {"auth": self.auth_service_url, "user": self.user_service_url, "restaurant": self.restaurant_service_url,
                "booking": self.booking_service_url, "payment": self.payment_service_url,
                "notification": self.notification_service_url}


settings = Settings()
