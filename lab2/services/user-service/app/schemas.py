import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, pattern=r"^\+?[0-9 ()-]{6,20}$", examples=["+373 69 123456"])
    city: str | None = Field(default=None, min_length=1, max_length=64, examples=["Chisinau"])
    preferences: str | None = Field(default=None, max_length=300, examples=["столик у окна"])


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: uuid.UUID
    email: str
    full_name: str
    phone: str | None
    city: str | None
    preferences: str | None
    created_at: datetime
    updated_at: datetime
