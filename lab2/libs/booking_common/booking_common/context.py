"""Контекст текущего запроса: request_id и пользователь. Используется логами, HTTP-клиентом и событиями,
чтобы один запрос можно было проследить через все сервисы (gateway → booking → restaurant → RabbitMQ → notification)."""
from __future__ import annotations

import uuid
from contextvars import ContextVar

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)


def new_request_id() -> str:
    return uuid.uuid4().hex


def get_request_id() -> str | None:
    return request_id_var.get()
