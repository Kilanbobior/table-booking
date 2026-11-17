import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128, examples=["Secret123!"])
    full_name: str = Field(min_length=1, max_length=120, examples=["Ivan Petrov"])


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=10)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: str
    role: str
    is_active: bool
    created_at: datetime


class RoleIn(BaseModel):
    role: Literal["customer", "admin"]


class PublicKey(BaseModel):
    kid: str
    alg: str = "RS256"
    public_key: str


class PublicKeys(BaseModel):
    keys: list[PublicKey]
