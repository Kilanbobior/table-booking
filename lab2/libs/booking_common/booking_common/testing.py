"""Помощники для тестов сервисов: тестовые JWT, InMemoryBus, доступ к опубликованным событиям.

Тесты сервиса не поднимают ни Postgres, ни RabbitMQ, ни соседние сервисы:
  * БД — SQLite-файл во временной папке (тот же SQLAlchemy-код);
  * брокер — InMemoryBus;
  * соседние сервисы — моки HTTP (respx);
  * JWT — подписываются тестовым RSA-ключом, сервис проверяет их тем же кодом, что и в продакшене."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from booking_common.events import InMemoryBus, make_event
from booking_common.security import PublicKeyProvider, TokenVerifier

_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE = _KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()
PUBLIC = _KEY.public_key().public_bytes(serialization.Encoding.PEM,
                                        serialization.PublicFormat.SubjectPublicKeyInfo).decode()
KID = "test-key"


def token(user_id: str | None = None, role: str = "customer", email: str = "user@example.com",
          ttl_min: int = 15, issuer: str = "booking-auth", audience: str = "booking") -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": user_id or str(uuid.uuid4()), "email": email, "role": role, "type": "access",
              "iss": issuer, "aud": audience, "iat": now, "exp": now + timedelta(minutes=ttl_min)}
    return jwt.encode(claims, PRIVATE, algorithm="RS256", headers={"kid": KID})


def headers(user_id: str | None = None, role: str = "customer", **kw) -> dict:
    return {"Authorization": f"Bearer {token(user_id, role, **kw)}"}


def use_test_keys(app) -> None:
    s = app.state.settings
    app.state.verifier = TokenVerifier(PublicKeyProvider("http://unused", static_keys={KID: PUBLIC}),
                                       s.jwt_issuer, s.jwt_audience)


def flush_events(client) -> list[dict]:
    """Прогнать outbox (обычно это делает фоновая задача) и вернуть всё, что опубликовано."""
    app = client.app
    client.portal.call(app.state.relay.flush)
    return app.state.bus.published


def deliver(client, type_: str, data: dict, producer: str = "test") -> dict:
    """Доставить событие в сервис так, как это сделал бы брокер."""
    event = make_event(type_, data, producer)
    client.portal.call(client.app.state.bus.publish, event)
    return event


__all__ = ["InMemoryBus", "token", "headers", "use_test_keys", "flush_events", "deliver", "PUBLIC", "KID"]
