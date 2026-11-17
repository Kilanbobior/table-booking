"""Auth Service — учётные записи, пароли, выпуск и отзыв JWT.

Публикует: user.registered
Подписки:  нет
БД:        auth_db (accounts, refresh_tokens, signing_keys, outbox)"""
import logging

import time

from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.crypto import hash_password, new_keypair
from app.models import Account, Base, SigningKey
from app.routes import router
from booking_common.app import ServiceSpec, create_service_app
from booking_common.security import PublicKeyProvider

log = logging.getLogger("auth")


class DbKeyProvider(PublicKeyProvider):
    """Публичные ключи берутся прямо из auth_db (без HTTP к самому себе). При нескольких репликах auth-service
    ключ, созданный соседней репликой, подхватывается при первом токене с незнакомым kid."""

    def __init__(self):
        super().__init__("http://unused", ttl=60.0)
        self.sessionmaker = None

    async def refresh(self) -> None:
        async with self.sessionmaker() as s:
            rows = (await s.execute(select(SigningKey).where(SigningKey.active.is_(True)))).scalars().all()
        self.keys = {k.kid: k.public_pem for k in rows}
        self.fetched_at = time.monotonic()


keys = DbKeyProvider()


async def startup(app: FastAPI) -> None:
    keys.sessionmaker = app.state.sessionmaker
    async with app.state.sessionmaker() as s:
        # ключ подписи: создаётся один раз и хранится в auth_db
        active = (await s.execute(select(SigningKey).where(SigningKey.active.is_(True)))).scalars().all()
        if not active:
            kid, priv, pub = new_keypair()
            s.add(SigningKey(kid=kid, private_pem=priv, public_pem=pub))
            await s.commit()
            active = (await s.execute(select(SigningKey).where(SigningKey.active.is_(True)))).scalars().all()
            log.info("signing key generated", extra={"kid": kid})
        keys.keys = {k.kid: k.public_pem for k in active}
        # администратор сервиса бронирования
        email = settings.admin_email.lower()
        if not await s.scalar(select(Account.id).where(Account.email == email)):
            try:                              # при нескольких репликах администратора может создать соседняя
                acc = Account(email=email, password_hash=hash_password(settings.admin_password), role="admin")
                s.add(acc)
                await s.flush()
                app.state.outbox.add(s, "user.registered", {"user_id": str(acc.id), "email": email,
                                                            "full_name": settings.admin_name, "role": "admin"})
                await s.commit()
                log.info("admin account created", extra={"email": email})
            except IntegrityError:
                await s.rollback()


def build(bus=None) -> FastAPI:
    app = create_service_app(ServiceSpec(
        settings=settings, title="Auth Service",
        description="Регистрация, вход, JWT (RS256), refresh-токены, роли.",
        base=Base, on_startup=startup, key_provider=keys, bus=bus))
    app.include_router(router)
    return app


app = build()
