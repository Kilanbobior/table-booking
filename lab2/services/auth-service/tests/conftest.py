"""Тесты сервиса изолированы: SQLite во временной папке вместо Postgres, InMemoryBus вместо RabbitMQ,
моки HTTP (respx) вместо соседних сервисов. Запуск из папки сервиса:  python -m pytest -q"""
import os
import sys
from pathlib import Path

os.environ.setdefault("BROKER", "memory")
os.environ.setdefault("LOG_LEVEL", "WARNING")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "database_url", f"sqlite+aiosqlite:///{tmp_path}/test.db")
    from app.main import build
    from booking_common.events import InMemoryBus
    from booking_common.testing import use_test_keys
    app = build(bus=InMemoryBus())
    if settings.service_name != "auth-service":
        use_test_keys(app)
    with TestClient(app) as c:
        yield c
