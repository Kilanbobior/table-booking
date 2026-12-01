# notification-service. Контекст сборки — корень lab2 (нужна общая библиотека libs/booking_common):
#   docker compose build notification-service      или      docker build -f services/notification-service/Dockerfile -t booking/notification-service:1.0 .
# Что в контекст попадает — задаёт services/notification-service/Dockerfile.dockerignore (только нужные этому сервису файлы).

# ── 1. builder: ставим зависимости в отдельное виртуальное окружение ─────────────────────────────────
FROM python:3.12-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_DEFAULT_TIMEOUT=60
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

# слой с зависимостями кэшируется: пересобирается, только если изменились requirements
COPY libs/booking_common/requirements.txt /build/common-requirements.txt
COPY services/notification-service/requirements.txt /build/requirements.txt
RUN pip install --retries 10 -r /build/common-requirements.txt -r /build/requirements.txt

# общая библиотека (без зависимостей — они уже стоят)
COPY libs/booking_common /build/booking_common
RUN pip install --no-deps /build/booking_common

# ── 2. runtime: только Python, venv и код сервиса — без pip-кэша, исходников библиотеки и инструментов сборки ─
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/opt/venv/bin:$PATH
RUN useradd --system --uid 10001 --no-create-home svc
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY services/notification-service/app ./app

# не root; секретов в образе нет — всё приходит из переменных окружения (ConfigMap / Secret / .env)
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
# exec-форма: uvicorn — PID 1 и корректно получает SIGTERM при остановке контейнера / пода
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
