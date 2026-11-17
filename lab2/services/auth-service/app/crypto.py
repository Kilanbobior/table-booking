"""Пароли (PBKDF2-SHA256, соль, 260 000 итераций — стандартная библиотека Python) и JWT (RS256)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ITERATIONS = 260_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, digest = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt), int(iters))
        return hmac.compare_digest(dk, base64.b64decode(digest))
    except (ValueError, TypeError):
        return False


DUMMY_HASH = hash_password(secrets.token_hex(8))   # сравниваем и для несуществующего email — без утечки по времени


def new_keypair() -> tuple[str, str, str]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()).decode()
    public_pem = key.public_key().public_bytes(serialization.Encoding.PEM,
                                               serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    return uuid.uuid4().hex[:16], private_pem, public_pem


def issue_access_token(*, kid: str, private_pem: str, user_id: str, email: str, role: str, issuer: str,
                       audience: str, ttl_min: int) -> tuple[str, int]:
    now = datetime.now(timezone.utc)
    claims = {"sub": user_id, "email": email, "role": role, "type": "access", "iss": issuer, "aud": audience,
              "iat": now, "exp": now + timedelta(minutes=ttl_min), "jti": uuid.uuid4().hex}
    return jwt.encode(claims, private_pem, algorithm="RS256", headers={"kid": kid}), ttl_min * 60


def new_refresh_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(48)
    return raw, hashlib.sha256(raw.encode()).hexdigest()


def hash_refresh(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
