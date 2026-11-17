"""Структурированные логи в JSON: одна строка = один объект
{"timestamp", "service", "level", "request_id", "logger", "message", ...дополнительные поля}.
Такие логи понимают Loki/ELK/CloudWatch, и по request_id видно весь путь запроса."""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

from booking_common.context import request_id_var, user_id_var

_RESERVED = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime", "taskName"}


class JsonFormatter(logging.Formatter):
    def __init__(self, service: str):
        super().__init__()
        self.service = service

    def format(self, record: logging.LogRecord) -> str:
        out = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(timespec="milliseconds"),
            "service": self.service,
            "level": record.levelname,
            "request_id": getattr(record, "request_id", None) or request_id_var.get(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        uid = user_id_var.get()
        if uid:
            out["user_id"] = uid
        for k, v in record.__dict__.items():          # поля из logger.info("...", extra={...})
            if k not in _RESERVED and k not in out and not k.startswith("_"):
                out[k] = v
        if record.exc_info:                            # stack trace — только в лог, клиенту не отдаётся
            out["exception"] = self.formatException(record.exc_info)
        return json.dumps(out, ensure_ascii=False, default=str)


def setup_logging(service: str, level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(service))
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
    for name in ("uvicorn", "uvicorn.error"):
        lg = logging.getLogger(name)
        lg.handlers[:] = []
        lg.propagate = True
    logging.getLogger("uvicorn.access").disabled = True   # доступ логирует наш middleware (с request_id)
    for noisy in ("aio_pika", "aiormq", "httpx", "httpcore", "sqlalchemy.engine"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
