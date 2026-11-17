"""Аутентификация и авторизация.

JWT подписывает только auth-service закрытым ключом RS256. Остальные сервисы и gateway проверяют подпись
публичным ключом, который берут у auth-service (GET /api/auth/public-key) и кэшируют. Секрет для подписи
никуда не раздаётся — скомпрометированный restaurant-service не сможет выпустить токен.

Роли: customer, admin. Вызовы сервис → сервис идут на /internal/* с заголовком X-Internal-Token
(gateway такие пути наружу не пропускает)."""
from __future__ import annotations

import hmac
import logging
import time
from dataclasses import dataclass

import httpx
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from booking_common.context import user_id_var
from booking_common.errors import Forbidden, Unauthorized, UpstreamError

log = logging.getLogger("security")


@dataclass(frozen=True)
class Principal:
    user_id: str
    email: str
    role: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


class PublicKeyProvider:
    """Публичные ключи auth-service по kid, с кэшем и перезапросом при неизвестном kid (ротация ключей)."""

    def __init__(self, auth_url: str, ttl: float = 300.0, static_keys: dict[str, str] | None = None):
        self.url = auth_url.rstrip("/") + "/api/auth/public-key"
        self.ttl = ttl
        self.keys: dict[str, str] = dict(static_keys or {})
        self.fetched_at = 0.0 if not static_keys else float("inf")

    async def refresh(self) -> None:
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.get(self.url)
                r.raise_for_status()
                data = r.json()
        except httpx.HTTPError as e:
            raise UpstreamError("Auth service is unavailable", status_code=503, code="auth_unavailable") from e
        self.keys = {k["kid"]: k["public_key"] for k in data["keys"]}
        self.fetched_at = time.monotonic()
        log.info("public keys loaded", extra={"kids": list(self.keys)})

    async def get(self, kid: str | None) -> str:
        stale = time.monotonic() - self.fetched_at > self.ttl
        if not self.keys or stale or (kid and kid not in self.keys):
            await self.refresh()
        if kid and kid in self.keys:
            return self.keys[kid]
        if not kid and len(self.keys) == 1:
            return next(iter(self.keys.values()))
        raise Unauthorized("Unknown token signing key", code="invalid_token")


class LocalKeyProvider(PublicKeyProvider):
    """Для самого auth-service: ключи берутся из его БД, без HTTP-запроса к себе."""

    def __init__(self):
        super().__init__("http://unused", ttl=float("inf"))
        self.fetched_at = float("inf")

    async def refresh(self) -> None:
        raise Unauthorized("Unknown token signing key", code="invalid_token")


class TokenVerifier:
    def __init__(self, keys: PublicKeyProvider, issuer: str, audience: str):
        self.keys, self.issuer, self.audience = keys, issuer, audience

    async def verify(self, token: str) -> Principal:
        try:
            header = jwt.get_unverified_header(token)
            key = await self.keys.get(header.get("kid"))
            claims = jwt.decode(token, key, algorithms=["RS256"], issuer=self.issuer, audience=self.audience,
                                options={"require": ["exp", "sub", "iss", "aud"]})
        except jwt.ExpiredSignatureError:
            raise Unauthorized("Token has expired", code="token_expired")
        except jwt.PyJWTError as e:
            raise Unauthorized(f"Invalid token: {e}", code="invalid_token")
        if claims.get("type", "access") != "access":
            raise Unauthorized("Access token required", code="invalid_token")
        return Principal(user_id=claims["sub"], email=claims.get("email", ""), role=claims.get("role", "customer"))


def bearer_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    scheme, _, token = auth.partition(" ")
    return token.strip() if scheme.lower() == "bearer" and token.strip() else None


_bearer = HTTPBearer(auto_error=False, description="JWT access token из POST /api/auth/login")


async def current_user(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> Principal:
    token = creds.credentials if creds else None
    if not token:
        raise Unauthorized("Missing bearer token", headers={"WWW-Authenticate": "Bearer"})
    principal = await request.app.state.verifier.verify(token)
    user_id_var.set(principal.user_id)
    return principal


def require_roles(*roles: str):
    async def dep(user: Principal = Depends(current_user)) -> Principal:
        if user.role not in roles:
            raise Forbidden(f"Requires role: {', '.join(roles)}")
        return user
    return dep


require_admin = require_roles("admin")


async def require_internal(request: Request) -> None:
    """Только для вызовов между сервисами внутри сети docker-compose."""
    expected = request.app.state.settings.internal_token
    got = request.headers.get("x-internal-token", "")
    if not hmac.compare_digest(got, expected):
        raise Forbidden("Internal endpoint", code="forbidden")


def ensure_owner_or_admin(user: Principal, owner_id: str) -> None:
    if not user.is_admin and str(owner_id) != user.user_id:
        # 404, а не 403: не раскрываем, что чужой ресурс существует
        from booking_common.errors import NotFound
        raise NotFound("Resource not found")
