"""Auth Service: регистрация, вход, обновление и отзыв токенов, публичный ключ для проверки JWT."""
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crypto import DUMMY_HASH, hash_password, hash_refresh, issue_access_token, new_refresh_token, verify_password
from app.models import Account, RefreshToken, SigningKey
from app.schemas import AccountOut, LoginIn, PublicKeys, RefreshIn, RegisterIn, RoleIn, TokenPair
from booking_common.db import get_session
from booking_common.errors import Conflict, NotFound, Unauthorized
from booking_common.security import Principal, current_user, require_admin

log = logging.getLogger("auth")
router = APIRouter(prefix="/api/auth", tags=["auth"])


async def active_key(session: AsyncSession) -> SigningKey:
    return (await session.execute(select(SigningKey).where(SigningKey.active.is_(True))
                                  .order_by(SigningKey.created_at.desc()))).scalars().first()


async def _issue(request: Request, session: AsyncSession, acc: Account) -> TokenPair:
    s = request.app.state.settings
    key = await active_key(session)
    access, ttl = issue_access_token(kid=key.kid, private_pem=key.private_pem, user_id=str(acc.id), email=acc.email,
                                     role=acc.role, issuer=s.jwt_issuer, audience=s.jwt_audience,
                                     ttl_min=s.access_token_ttl_min)
    raw, digest = new_refresh_token()
    session.add(RefreshToken(account_id=acc.id, token_hash=digest,
                             expires_at=datetime.now(timezone.utc) + timedelta(days=s.refresh_token_ttl_days)))
    return TokenPair(access_token=access, refresh_token=raw, expires_in=ttl)


@router.post("/register", response_model=AccountOut, status_code=status.HTTP_201_CREATED,
             summary="Регистрация гостя", responses={409: {"description": "Email уже занят"}})
async def register(body: RegisterIn, request: Request, session: AsyncSession = Depends(get_session)):
    email = body.email.lower()
    if await session.scalar(select(Account.id).where(Account.email == email)):
        raise Conflict("Email is already registered", code="email_taken")
    acc = Account(email=email, password_hash=hash_password(body.password), role="customer")
    session.add(acc)
    await session.flush()
    # профиль создаст user-service, приветственное письмо — notification-service (асинхронно, через RabbitMQ)
    request.app.state.outbox.add(session, "user.registered",
                                 {"user_id": str(acc.id), "email": email, "full_name": body.full_name,
                                  "role": acc.role})
    await session.commit()
    log.info("account registered", extra={"account_id": str(acc.id)})
    return acc


@router.post("/login", response_model=TokenPair, summary="Вход: access-токен (JWT, 15 мин) + refresh-токен",
             responses={401: {"description": "Неверный email или пароль"}})
async def login(body: LoginIn, request: Request, session: AsyncSession = Depends(get_session)):
    acc = await session.scalar(select(Account).where(Account.email == body.email.lower()))
    ok = verify_password(body.password, acc.password_hash if acc else DUMMY_HASH)
    if not acc or not ok or not acc.is_active:
        log.info("login failed", extra={"email_domain": body.email.split("@")[-1]})
        raise Unauthorized("Invalid email or password", code="invalid_credentials")
    pair = await _issue(request, session, acc)
    await session.commit()
    return pair


@router.post("/refresh", response_model=TokenPair, summary="Новая пара токенов по refresh-токену (ротация)")
async def refresh(body: RefreshIn, request: Request, session: AsyncSession = Depends(get_session)):
    rt = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_refresh(body.refresh_token)))
    now = datetime.now(timezone.utc)
    if not rt or rt.revoked_at or rt.expires_at.replace(tzinfo=rt.expires_at.tzinfo or timezone.utc) < now:
        raise Unauthorized("Refresh token is invalid or expired", code="invalid_refresh_token")
    acc = await session.get(Account, rt.account_id)
    if not acc or not acc.is_active:
        raise Unauthorized("Account is disabled", code="invalid_refresh_token")
    rt.revoked_at = now                     # старый refresh-токен одноразовый
    pair = await _issue(request, session, acc)
    await session.commit()
    return pair


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Отозвать refresh-токен")
async def logout(body: RefreshIn, session: AsyncSession = Depends(get_session)):
    rt = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_refresh(body.refresh_token)))
    if rt and not rt.revoked_at:
        rt.revoked_at = datetime.now(timezone.utc)
        await session.commit()
    return Response(status_code=204)


@router.get("/me", summary="Кто я (данные из токена)")
async def me(user: Principal = Depends(current_user)):
    return {"user_id": user.user_id, "email": user.email, "role": user.role}


@router.get("/public-key", response_model=PublicKeys, summary="Публичные ключи для проверки JWT (для gateway и сервисов)")
async def public_key(session: AsyncSession = Depends(get_session)):
    keys = (await session.execute(select(SigningKey).where(SigningKey.active.is_(True)))).scalars().all()
    return {"keys": [{"kid": k.kid, "public_key": k.public_pem} for k in keys]}


@router.get("/users", response_model=list[AccountOut], summary="Все учётные записи (admin)")
async def list_accounts(_: Principal = Depends(require_admin), session: AsyncSession = Depends(get_session)):
    return (await session.execute(select(Account).order_by(Account.created_at))).scalars().all()


@router.patch("/users/{account_id}/role", response_model=AccountOut, summary="Изменить роль (admin)")
async def set_role(account_id: uuid.UUID, body: RoleIn, _: Principal = Depends(require_admin),
                   session: AsyncSession = Depends(get_session)):
    acc = await session.get(Account, account_id)
    if not acc:
        raise NotFound("Account not found")
    acc.role = body.role
    await session.commit()
    return acc
