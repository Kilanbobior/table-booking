# notification-service — образ собирается из корня репозитория: docker compose build notification-service
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# общая библиотека ставится как обычный pip-пакет
COPY libs/booking_common /tmp/booking_common
RUN pip install /tmp/booking_common && rm -rf /tmp/booking_common

COPY services/notification-service/requirements.txt .
RUN pip install -r requirements.txt
COPY services/notification-service/app ./app

RUN useradd --system --uid 10001 svc
USER svc
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
