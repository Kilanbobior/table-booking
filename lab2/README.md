# Лабораторная работа №2. Микросервисный сервис бронирования столиков (TableBook)

## 1. Описание

**TableBook** — backend сервиса бронирования столиков в ресторанах из **6 независимых микросервисов** и
**API Gateway**:
- гость регистрируется, ищет ресторан, смотрит свободное время, бронирует столик, оплачивает депозит, получает письма;
- администратор ведёт рестораны и столики, отмечает «гость пришёл» и «визит завершён».

У каждого сервиса своя ответственность, свой API, своя база данных, своя конфигурация, логи и обработка ошибок, и
каждый запускается отдельно. Сервисы общаются синхронно (REST) и асинхронно (события через RabbitMQ).

Жизненный цикл брони: `pending_deposit` (столик удержан) → `confirmed` (депозит оплачен) → `seated` (гость в зале)
→ `completed`. Неоплаченную бронь гость может отменить; если депозит не прошёл, бронь отменяется сама, и столик
освобождается.

## 2. Архитектура

```mermaid
flowchart LR
    C([Браузер]) --> F[frontend<br/>nginx :3000] --> G[API Gateway<br/>routing · JWT · rate limit<br/>aggregation · logging]
    G --> A[auth-service]
    G --> U[user-service]
    G --> R[restaurant-service]
    G --> B[booking-service]
    G --> Pay[payment-service]
    G --> N[notification-service]
    G -.rate limit.-> RD[(Redis)]
    B -- REST: имя, телефон --> U
    B -- REST: подобрать и удержать столик --> R
    Pay -- REST: бронь --> B
    A --> DA[(auth_db)]
    U --> DU[(user_db)]
    R --> DR[(restaurant_db)]
    B --> DB[(booking_db)]
    Pay --> DPay[(payment_db)]
    N --> DN[(notification_db)]
    A & U & R & B & Pay -- события --> MQ{{RabbitMQ<br/>tablebooking.events}}
    MQ -- события --> U & R & B & Pay & N
    N -- SMTP --> M[Mailpit]
```

| Сервис | Ответственность | API | Публикует | Подписан на |
|---|---|---|---|---|
| **auth-service** | учётные записи, пароли, JWT, роли | `/api/auth/*` | `user.registered` | — |
| **user-service** | профиль гостя: имя, телефон, город, пожелания | `/api/users/*` | `user.profile_updated` | `user.registered` |
| **restaurant-service** | рестораны, столики, часы работы, свободное время, удержание столиков | `/api/restaurants/*`, `/api/cuisines` | `restaurant.deposit_changed` | `booking.cancelled`, `booking.confirmed` |
| **booking-service** | создание и жизненный цикл брони | `/api/bookings/*` | `booking.created/confirmed/cancelled/seated/completed` | `payment.succeeded`, `payment.failed` |
| **payment-service** | оплата депозита через платёжного провайдера (имитация) | `/api/payments/*` | `payment.succeeded`, `payment.failed` | `booking.created`, `booking.cancelled` |
| **notification-service** | email-уведомления | `/api/notifications` | — | 8 типов событий |
| **API Gateway** | routing, аутентификация, rate limiting, агрегация, логи, единая документация | всё `/api/*` | — | — |

Подробно — почему границы именно такие, сценарий бронирования (saga), что будет при отказе каждого компонента:
[**docs/architecture.md**](docs/architecture.md). Все события и их данные: [docs/events.md](docs/events.md).

### Взаимодействие сервисов

**Синхронно (REST, внутренние эндпоинты `/internal/*`).** Используется, когда ответ нужен, чтобы продолжить:
- booking → user: имя и телефон гостя;
- booking → restaurant: подобрать свободный столик и удержать его (`409 no_tables_available`, если мест нет);
- payment → booking: запасной путь, если событие ещё не дошло.

Свойства клиента сервис → сервис: таймаут 5 с; повторы только для GET; `X-Request-ID` передаётся дальше; ошибки
соседа переводятся в 502/503/504.

**Асинхронно (RabbitMQ, topic exchange).** Используется, чтобы сообщить о факте:
- регистрация → профиль и письмо;
- бронь создана → платёж депозита и письмо;
- депозит оплачен / отклонён → статус брони;
- бронь отменена → столик освобождается.

Надёжность событий:
- **transactional outbox**: событие сохраняется в одной транзакции с данными и не теряется, если брокер лежит;
- **идемпотентные потребители**: повторное событие не обрабатывается дважды;
- **ретраи + dead-letter очередь** для событий, которые не удалось обработать;
- обработчики **не зависят от порядка событий** (отмена может прийти раньше создания).

**Двойное бронирование исключено:** restaurant-service подбирает столик под блокировкой строки ресторана
(`SELECT … FOR UPDATE`), поэтому даже при двух репликах два гостя не получат один столик на пересекающееся время.

### База данных: database per service

Один сервер PostgreSQL, **6 отдельных баз**: `auth_db`, `user_db`, `restaurant_db`, `booking_db`, `payment_db`,
`notification_db`. У каждой базы свой пользователь Postgres, а подключение к чужим базам запрещено
(`infrastructure/postgres/01-create-databases.sh`). Сервис не может прочитать чужие таблицы, данные других
сервисов он получает через API или из событий. Сервер один ради экономии ресурсов ноутбука: любую базу можно
вынести на отдельный сервер, сменив только `DATABASE_URL` сервиса.

## 3. Технологии

| Компонент | Выбор | Почему | Рассматривали |
|---|---|---|---|
| Язык / фреймворк | **Python 3.12 + FastAPI** | async из коробки (много сетевых вызовов между сервисами); OpenAPI/Swagger генерируется из кода; валидация через Pydantic | Spring Boot: тяжелее образы (~300 МБ JVM на сервис × 7) и дольше старт; Go: больше ручного кода |
| БД | **PostgreSQL 16** | транзакции (удержание столика и outbox), `SELECT … FOR UPDATE` против двойного бронирования, надёжность | MongoDB: гибкая схема не нужна, а транзакции и блокировки строк важны |
| ORM | **SQLAlchemy 2 (async) + asyncpg** | стандарт для Python, асинхронный драйвер, тот же код работает с SQLite в тестах | — |
| Брокер | **RabbitMQ** | topic exchange, очередь на подписчика, ack, dead-letter очереди, веб-интерфейс | Kafka: избыточна для доменных событий такого объёма; NATS: без DLQ из коробки |
| Кэш / счётчики | **Redis** | атомарные счётчики с TTL для rate limiting, общие для всех экземпляров gateway | счётчики в памяти gateway не работают при нескольких экземплярах |
| Аутентификация | **JWT RS256** | проверять может любой сервис, выпускать — только auth-service | HS256 с общим секретом: компрометация любого сервиса позволила бы подделывать токены |
| Почта | **Mailpit** | тестовый SMTP-сервер с веб-интерфейсом | — |
| Запуск | **Docker Compose** | вся система одной командой, healthcheck'и и порядок старта | Kubernetes — в лабораторной №3 (`../lab3`) |

Общий инфраструктурный код (логи, ошибки, JWT, события, outbox, HTTP-клиент, health) вынесен в библиотеку
`libs/booking_common`. Её, как обычный pip-пакет, ставит в образ каждый сервис. Бизнес-логики в ней нет.

## 4. Установка

Нужен только [Docker Desktop](https://www.docker.com/products/docker-desktop/) (для `demo.py` — любой Python 3.10+).

```bash
git clone <адрес репозитория> && cd <папка>/lab2
cp .env.example .env          # необязательно: без .env используются значения по умолчанию
```

## 5. Запуск

```bash
docker compose up -d --build        # первый раз ~3–5 мин (скачиваются образы); дальше ~30 с
docker compose ps                   # все сервисы должны быть healthy
python scripts/demo.py              # сценарий бронирования по шагам (только стандартная библиотека Python)
```

| Что | Адрес |
|---|---|
| **Сайт бронирования (UI)** | **http://localhost:3000** — рестораны, свободное время, бронь, депозит, уведомления, админка |
| API (единая точка входа) | http://localhost:8000 |
| **Swagger UI всех сервисов** | **http://localhost:8000/docs** (сервис выбирается в списке справа вверху) |
| Состояние всех сервисов | http://localhost:8000/api/status |
| RabbitMQ: очереди, сообщения, DLQ | http://localhost:15672 (логин `tablebook` / `tablebook_pass`) |
| Mailpit: письма гостям | http://localhost:8025 |

Сайт (`frontend/`, nginx + чистый JS) — не микросервис. Он обращается только к API Gateway (`/api/*`
проксируется на gateway) и показывает, что происходит внутри: ожидание событий («платёж создаётся…»,
«ждём payment.succeeded…»), коды ошибок с `request_id`, состояние сервисов внизу страницы.

Администратор создаётся при первом запуске: `admin@example.com` / `Admin123!` (меняется в `.env`).
При первом запуске добавляются 5 демо-ресторанов Кишинёва со столиками (один из них, **Chef's Table**, —
с единственным столиком: на нём удобно показывать «нет свободных столиков»).

```bash
docker compose logs -f booking-service    # JSON-логи сервиса
docker compose stop restaurant-service    # показать независимость: остальные сервисы работают
docker compose down                       # остановить (данные сохраняются в volume)
docker compose down -v                    # остановить и удалить данные
```

## 6. Configuration

Вся конфигурация передаётся через переменные окружения (12-factor). В каждом сервисе она описана в
`app/config.py` классом pydantic-settings: там типы и безопасные значения по умолчанию для локального запуска.
Значения задаются в `docker-compose.yml`, секреты — в `.env` (шаблон — `.env.example`). В Kubernetes те же
переменные приходят из ConfigMap и Secret (lab3). Код и образы при этом не меняются.

| Переменная | Где | Назначение |
|---|---|---|
| `DATABASE_URL` | все сервисы | своя база сервиса (`postgresql+asyncpg://<svc>_svc:<пароль>@postgres:5432/<svc>_db`) |
| `BROKER`, `RABBITMQ_URL` | все сервисы | брокер событий (`rabbitmq`; `redis` — Redis Streams для запуска без Docker) |
| `AUTH_URL` | все сервисы | откуда брать публичный ключ JWT |
| `USER_SERVICE_URL`, `RESTAURANT_SERVICE_URL`, `BOOKING_SERVICE_URL` | booking, payment, gateway | адреса соседей для REST |
| `INTERNAL_TOKEN` | все сервисы | секрет для `/internal/*` |
| `BOOKING_DURATION_MIN`, `SLOT_STEP_MIN`, `MAX_DAYS_AHEAD` | restaurant | длительность брони (120 мин), шаг слотов (30 мин), горизонт бронирования (60 дней) |
| `LOG_LEVEL` | все | уровень логов |
| `DB_CONNECT_RETRIES`, `BROKER_CONNECT_RETRIES` | все | сколько ждать БД и брокер при старте |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | auth | администратор, создаётся при первом запуске |
| `SMTP_HOST`, `SMTP_PORT` | notification | почтовый сервер (Mailpit); пусто — письма только в лог и БД |
| `PROVIDER_LATENCY_MS`, `PROVIDER_TIMEOUT_S`, `MAX_AMOUNT` | payment | имитация платёжного провайдера |
| `REDIS_URL`, `RATE_LIMIT_PER_MINUTE`, `AUTH_RATE_LIMIT_PER_MINUTE` | gateway | rate limiting |

Время брони — **местное время ресторана** (`2026-12-24T19:00:00`, без часового пояса), шаг 30 минут, бронь
длится 2 часа и должна закончиться до закрытия.

## 7. API

Полный список (≈50 эндпоинтов, с уровнем доступа): [**docs/api.md**](docs/api.md). Интерактивно: http://localhost:8000/docs.

```
POST  /api/auth/register                       регистрация
POST  /api/auth/login                          вход → access (JWT, 15 мин) + refresh
POST  /api/auth/refresh                        новая пара токенов
GET   /api/users/me                            мой профиль
PATCH /api/users/me                            имя, телефон, город, пожелания

GET   /api/restaurants?search=&cuisine=&city=&guests=&limit=&offset=
GET   /api/restaurants/{id}                    карточка ресторана
GET   /api/restaurants/{id}/tables             столики
GET   /api/restaurants/{id}/availability?date=2026-12-24&guests=4   свободное время
GET   /api/cuisines                            кухни для фильтра
POST  /api/restaurants                         (admin)
PATCH /api/restaurants/{id}                    (admin) часы работы, депозит, …
POST  /api/restaurants/{id}/tables             (admin) новый столик

POST  /api/bookings                            {"restaurant_id":"…","starts_at":"2026-12-24T19:00:00","guests":4,"comment":"…"}
GET   /api/bookings                            мои брони (admin: ?all=true)
GET   /api/bookings/{id}
POST  /api/bookings/{id}/cancel                отменить до оплаты депозита
PATCH /api/bookings/{id}/status                (admin) seated / completed
GET   /api/bookings/{id}/summary               агрегация в gateway: бронь + депозит

GET   /api/payments/{booking_id}
POST  /api/payments/{booking_id}/pay           {"card_token":"tok_visa"}   (tok_declined, tok_insufficient_funds, tok_timeout)
GET   /api/notifications                       мои уведомления

GET   /health   GET /ready                     у каждого сервиса и gateway
GET   /api/status                              готовность всех сервисов
```

Ошибки у всех сервисов в одном формате `{"error": {"code", "message", "request_id", "details"}}`, без stack trace.

## 8. Примеры использования

```bash
# регистрация и вход
curl -X POST localhost:8000/api/auth/register -H "Content-Type: application/json" \
     -d '{"email":"ann@example.com","password":"Secret123!","full_name":"Ann"}'
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login -H "Content-Type: application/json" \
     -d '{"email":"ann@example.com","password":"Secret123!"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# телефон, поиск ресторана, свободное время, бронь, депозит
curl -X PATCH localhost:8000/api/users/me -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
     -d '{"phone":"+373 69 123456"}'
curl "localhost:8000/api/restaurants?cuisine=italian&guests=4"
curl "localhost:8000/api/restaurants/<id>/availability?date=2026-12-24&guests=4"
curl -X POST localhost:8000/api/bookings -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
     -d '{"restaurant_id":"<id>","starts_at":"2026-12-24T19:00:00","guests":4}'
curl -X POST localhost:8000/api/payments/<booking_id>/pay -H "Authorization: Bearer $TOKEN" \
     -H "Content-Type: application/json" -d '{"card_token":"tok_visa"}'
curl localhost:8000/api/bookings/<booking_id>/summary -H "Authorization: Bearer $TOKEN"     # бронь + депозит
```

Удобнее всего — **сайт** http://localhost:3000, **Swagger** http://localhost:8000/docs или `python scripts/demo.py`
(весь сценарий по шагам, включая «нет свободных столиков», отказ депозита и освобождение столика).

## 9. Тестирование

**86 тестов.** Все прогнаны.

- **68 unit/интеграционных** тестов по сервисам: `libs/booking_common`, 6 сервисов, gateway. Каждый сервис
  тестируется изолированно: SQLite вместо Postgres, in-memory шина вместо RabbitMQ, моки HTTP (respx) вместо
  соседних сервисов, тестовые JWT. Среди них: подбор самого маленького подходящего столика, запрет двойного
  бронирования, часы работы, бронь в прошлом, идемпотентность удержания, события в «неправильном» порядке.
- **18 сквозных (e2e)** через gateway на поднятой системе (`tests/e2e`): регистрация, валидация, токены и их
  ротация, права admin, поиск ресторанов и свободного времени, бронь без телефона, ошибки времени, двойное
  бронирование, успешная бронь с депозитом и письмами, отказ депозита с освобождением столика, отмена гостем,
  таймаут провайдера, чужая бронь, добавление ресторана, rate limiting.

```bash
pip install -r requirements-dev.txt
python scripts/run_tests.py             # unit-тесты всех сервисов
python scripts/run_tests.py --e2e       # + e2e (после docker compose up)
```

Без Docker систему можно запустить процессами (нужны локальные PostgreSQL и Redis; брокер — Redis Streams):
`python scripts/run_local.py`.

## 10. Результаты

| Требование | Реализация |
|---|---|
| 5–6+ backend-микросервисов | 6 сервисов в `services/` + gateway; у каждого свой Dockerfile, конфигурация и БД |
| REST API | FastAPI, валидация Pydantic, коды 201/204/400/401/402/403/404/409/429/5xx |
| Взаимодействие сервисов | REST (`booking_common/http.py`) + RabbitMQ (`booking_common/events.py`), outbox/inbox (`booking_common/outbox.py`) |
| База данных | PostgreSQL, своя база и пользователь на сервис, SQLAlchemy 2 (async) |
| Обработка ошибок | единый формат ошибок без stack trace (`booking_common/errors.py`); таймауты, недоступность соседей, ошибки БД |
| Logging | JSON: `timestamp, service, level, request_id, message` + поля; `X-Request-ID` через все сервисы и события |
| Configuration management | переменные окружения + pydantic-settings (`app/config.py` каждого сервиса), секреты в `.env` |
| Authentication / authorization | JWT RS256, refresh-токены, роли customer/admin, проверка владельца брони |
| Документация API | OpenAPI/Swagger у каждого сервиса + общий Swagger UI в gateway, `docs/api.md`, `docs/openapi/*.json` |
| Health check | `/health` (liveness), `/ready` (БД, брокер, зависимости), healthcheck в docker-compose |
| API Gateway | routing, authentication, rate limiting (Redis), aggregation, logging (`gateway/app/main.py`) |

Пример строки лога (одна строка JSON):

```json
{"timestamp": "2026-11-17T10:18:47.639+00:00", "service": "booking-service", "level": "INFO",
 "request_id": "2ddb17a467394bbfad6c38bbc4dddc60", "logger": "bookings", "message": "booking created",
 "user_id": "dd9481f1-…", "booking_id": "8437b615-…", "table": "T3"}
```

Структура:

```
lab2/
├── README.md, docker-compose.yml, .env.example, requirements-dev.txt
├── services/
│   ├── auth-service/            app/{main,config,models,schemas,routes,crypto}.py, tests/, Dockerfile
│   ├── user-service/            app/…, tests/, Dockerfile
│   ├── restaurant-service/      app/…, tests/, Dockerfile
│   ├── booking-service/         app/…, tests/, Dockerfile
│   ├── payment-service/         app/… (+ provider.py — имитация платёжного провайдера), tests/, Dockerfile
│   └── notification-service/    app/… (+ mailer.py, templates.py), tests/, Dockerfile
├── gateway/                     app/{main,config,ratelimit}.py, tests/, Dockerfile
├── frontend/                    сайт: index.html, app.js, styles.css, nginx.conf, Dockerfile
├── libs/booking_common/         общая библиотека: app, config, logs, errors, security, events, outbox, http, db
├── infrastructure/postgres/     создание баз и пользователей (database per service)
├── tests/e2e/                   сквозные тесты через gateway
├── scripts/                     demo.py, run_tests.py, run_local.py
└── docs/                        architecture.md, events.md, api.md, openapi/*.json
```

## 11. Выводы

- Сервис бронирования разделён на 6 сервисов по бизнес-возможностям. У каждого своя база, свой API и своя
  конфигурация, каждый запускается и масштабируется независимо.
- Синхронный REST используется только там, где без ответа нельзя продолжить (телефон гостя, свободный столик).
  Остальное взаимодействие идёт через события RabbitMQ. Поэтому падение notification- или payment-service не
  мешает бронировать.
- Согласованность данных без распределённых транзакций обеспечена так:
  - saga — компенсации (депозит не прошёл → бронь отменена → столик освобождён);
  - transactional outbox — события не теряются;
  - идемпотентные потребители — повторные события не обрабатываются дважды;
  - обработчики не зависят от порядка событий.
- Главное бизнес-правило — один столик на одно время — проверяется в одном месте (restaurant-service) под
  блокировкой строки, поэтому выполняется и при нескольких репликах.
- Цена микросервисов — сложность: 12 контейнеров вместо одного процесса, данные согласованы не мгновенно
  (eventual consistency), гонки событий проявляются только на настоящем брокере (их поймали e2e-тесты в CI).
  Для сервиса такого размера монолит был бы проще; микросервисы оправданы, когда части системы развивают разные
  команды и масштабируют независимо.

**Ограничения:** схема БД создаётся при старте (`create_all`), миграций Alembic нет; платёжный провайдер и почта
имитируются; нет distributed tracing и метрик (трассировка — через `request_id` в логах); часовой пояс у всех
ресторанов один.
