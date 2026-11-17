"""Единый формат ошибок для всех сервисов и gateway:

    {"error": {"code": "not_found", "message": "Restaurant not found", "request_id": "…", "details": …}}

Покрывает: неверные входные данные (400), нет авторизации (401/403), нет ресурса (404), конфликт (409),
ошибки/таймауты других сервисов (502/503/504), ошибки БД (503), всё прочее (500).
Stack trace клиенту не отдаётся никогда — только в лог."""
from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from booking_common.context import get_request_id

log = logging.getLogger("errors")

_STATUS_CODES = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found",
                 405: "method_not_allowed", 409: "conflict", 422: "validation_error", 429: "rate_limited",
                 500: "internal_error", 502: "upstream_error", 503: "service_unavailable", 504: "upstream_timeout"}


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None,
                 details: Any = None, headers: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details
        self.headers = headers


class BadRequest(AppError):
    status_code, code = 400, "bad_request"


class Unauthorized(AppError):
    status_code, code = 401, "unauthorized"


class Forbidden(AppError):
    status_code, code = 403, "forbidden"


class NotFound(AppError):
    status_code, code = 404, "not_found"


class Conflict(AppError):
    status_code, code = 409, "conflict"


class UpstreamError(AppError):
    """Другой сервис вернул 5xx, недоступен или не ответил вовремя."""
    status_code, code = 502, "upstream_error"


def error_body(status: int, code: str, message: str, details: Any = None) -> dict:
    body = {"code": code, "message": message, "request_id": get_request_id()}
    if details is not None:
        body["details"] = details
    return {"error": body}


def error_response(status: int, code: str, message: str, details: Any = None, headers: dict | None = None):
    return JSONResponse(error_body(status, code, message, details), status_code=status, headers=headers)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        level = logging.WARNING if exc.status_code >= 500 else logging.INFO
        log.log(level, "%s: %s", exc.code, exc.message, extra={"status": exc.status_code})
        return error_response(exc.status_code, exc.code, exc.message, exc.details, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]}
                   for e in exc.errors()]
        return error_response(400, "validation_error", "Invalid request data", details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        code = _STATUS_CODES.get(exc.status_code, "error")
        msg = exc.detail if isinstance(exc.detail, str) else code.replace("_", " ")
        return error_response(exc.status_code, code, msg, headers=getattr(exc, "headers", None))

    @app.exception_handler(IntegrityError)
    async def _integrity(_: Request, exc: IntegrityError):
        log.info("integrity error: %s", exc.orig)
        return error_response(409, "conflict", "Resource conflicts with existing data")

    @app.exception_handler(SQLAlchemyError)
    async def _db(_: Request, exc: SQLAlchemyError):
        log.error("database error", exc_info=exc)
        status = 503 if isinstance(exc, (OperationalError, DBAPIError)) else 500
        return error_response(status, "database_error", "Database is temporarily unavailable")

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        log.error("unhandled error", exc_info=exc)
        return error_response(500, "internal_error", "Internal server error")
