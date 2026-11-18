"""Запуск всей системы без Docker (для разработки): каждый сервис — отдельный процесс uvicorn.

Нужны локально: PostgreSQL с базами из infrastructure/postgres/01-create-databases.sh и Redis.
Брокер по умолчанию — Redis Streams (BROKER=redis), чтобы не ставить RabbitMQ; в docker-compose — RabbitMQ.

    python scripts/run_local.py            # Ctrl+C — остановить всё
    BROKER=rabbitmq python scripts/run_local.py
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PG = os.environ.get("PG_HOST", "localhost:5432")
LOG_DIR = Path(os.environ.get("LOG_DIR", ROOT / ".local-logs"))

SERVICES = [  # имя, папка, порт, база
    ("auth", "services/auth-service", 8001, "auth"),
    ("user", "services/user-service", 8002, "user"),
    ("restaurant", "services/restaurant-service", 8003, "restaurant"),
    ("booking", "services/booking-service", 8004, "booking"),
    ("payment", "services/payment-service", 8005, "payment"),
    ("notification", "services/notification-service", 8006, "notification"),
    ("gateway", "gateway", 8000, None),
]


def env_for(db: str | None) -> dict:
    e = dict(os.environ)
    e.setdefault("BROKER", "redis")
    e.setdefault("REDIS_URL", "redis://localhost:6379/0")
    e.setdefault("INTERNAL_TOKEN", "local-internal-token")
    e.setdefault("AUTH_URL", "http://localhost:8001")
    e.setdefault("PROVIDER_LATENCY_MS", "200")
    for name, _, port, _ in SERVICES:
        if name != "gateway":
            e.setdefault(f"{name.upper()}_SERVICE_URL", f"http://localhost:{port}")
    if db:
        e["DATABASE_URL"] = f"postgresql+asyncpg://{db}_svc:{db}_pass@{PG}/{db}_db"
    return e


def main() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    procs = []
    for name, folder, port, db in SERVICES:
        log = open(LOG_DIR / f"{name}.log", "w", encoding="utf-8")
        p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
                             cwd=ROOT / folder, env=env_for(db), stdout=log, stderr=subprocess.STDOUT)
        procs.append((name, p))
        print(f"{name:13s} http://localhost:{port}   log: {LOG_DIR / (name + '.log')}")
    print("\nGateway: http://localhost:8000/docs   статус: http://localhost:8000/api/status   (Ctrl+C — стоп)")
    try:
        while all(p.poll() is None for _, p in procs):
            time.sleep(1)
        for name, p in procs:
            if p.poll() is not None:
                print(f"{name} exited with code {p.returncode}, see its log")
    except KeyboardInterrupt:
        pass
    finally:
        for _, p in procs:
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
        for _, p in procs:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
