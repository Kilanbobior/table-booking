# API: все эндпоинты

Все запросы клиентов идут через API Gateway `http://localhost:8000`. Интерактивная документация (Swagger UI,
все сервисы в одном месте): **http://localhost:8000/docs**. OpenAPI-спецификации лежат в `docs/openapi/`.

Доступ: **публичный** — без токена; **JWT** — заголовок `Authorization: Bearer <access_token>`;
**admin** — JWT с ролью admin; **internal** — только между сервисами (gateway наружу не пропускает).

## API Gateway

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/docs` | публичный | Swagger UI всех сервисов |
| GET | `/api/status` | публичный | Готовность всех сервисов (их `/ready`) |
| GET | `/api/bookings/{booking_id}/summary` | JWT | Агрегация: бронь + депозит одним запросом |
| GET | `/health`, `/ready` | — | Состояние gateway (Redis) |
| * | `/api/...` | по сервису | Проксирование в сервис по префиксу пути |

## Auth Service

Регистрация, вход, JWT (RS256), refresh-токены, роли.

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | — | Liveness: процесс жив |
| GET | `/ready` | — | Readiness: БД и брокер доступны |
| POST | `/api/auth/register` | публичный | Регистрация гостя |
| POST | `/api/auth/login` | публичный | Вход: access-токен (JWT, 15 мин) + refresh-токен |
| POST | `/api/auth/refresh` | публичный | Новая пара токенов по refresh-токену (ротация) |
| POST | `/api/auth/logout` | публичный | Отозвать refresh-токен |
| GET | `/api/auth/me` | JWT | Кто я (данные из токена) |
| GET | `/api/auth/public-key` | публичный | Публичные ключи для проверки JWT (для gateway и сервисов) |
| GET | `/api/auth/users` | admin | Все учётные записи (admin) |
| PATCH | `/api/auth/users/{account_id}/role` | admin | Изменить роль (admin) |

## User Service

Профили гостей: имя, телефон, город, пожелания.

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | — | Liveness: процесс жив |
| GET | `/ready` | — | Readiness: БД и брокер доступны |
| GET | `/api/users/me` | JWT | Мой профиль |
| PATCH | `/api/users/me` | JWT | Изменить профиль / телефон |
| GET | `/api/users/{user_id}` | JWT | Профиль пользователя (свой или admin) |
| GET | `/api/users` | admin | Все профили (admin) |
| GET | `/internal/users/{user_id}` | internal | Профиль для других сервисов (booking-service) |

## Restaurant Service

Рестораны, столики, свободное время и удержание столиков под брони.

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | — | Liveness: процесс жив |
| GET | `/ready` | — | Readiness: БД и брокер доступны |
| GET | `/api/restaurants` | публичный | Рестораны: поиск, фильтры, пагинация |
| POST | `/api/restaurants` | admin | Добавить ресторан (admin) |
| GET | `/api/restaurants/{restaurant_id}` | публичный | Карточка ресторана |
| PATCH | `/api/restaurants/{restaurant_id}` | admin | Изменить ресторан (admin) |
| DELETE | `/api/restaurants/{restaurant_id}` | admin | Скрыть ресторан (admin, мягкое удаление) |
| GET | `/api/restaurants/{restaurant_id}/tables` | публичный | Столики ресторана |
| POST | `/api/restaurants/{restaurant_id}/tables` | admin | Добавить столик (admin) |
| GET | `/api/cuisines` | публичный | Кухни (для фильтра) |
| GET | `/api/restaurants/{restaurant_id}/availability` | публичный | Свободное время на дату: сколько подходящих столиков свободно в каждом слоте |
| PATCH | `/api/restaurants/{restaurant_id}/tables/{table_id}` | admin | Изменить / убрать столик (admin) |
| POST | `/internal/holds` | internal | Подобрать и удержать свободный столик под бронь |
| POST | `/internal/holds/{booking_id}/release` | internal | Освободить столик (компенсация) |

## Booking Service

Бронирование столиков: создание, статусы, отмена.

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | — | Liveness: процесс жив |
| GET | `/ready` | — | Readiness: БД и брокер доступны |
| POST | `/api/bookings` | JWT | Забронировать столик |
| GET | `/api/bookings` | JWT | Мои брони (admin: all=true — все) |
| GET | `/api/bookings/{booking_id}` | JWT | Бронь (своя или admin) |
| POST | `/api/bookings/{booking_id}/cancel` | JWT | Отменить бронь до оплаты депозита |
| PATCH | `/api/bookings/{booking_id}/status` | admin | Гость пришёл / визит завершён (admin) |
| GET | `/internal/bookings/{booking_id}` | internal | Бронь для других сервисов (payment-service) |

## Payment Service

Оплата депозита за бронь через платёжного провайдера (тестовый режим: токены tok_visa, tok_declined, …).

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | — | Liveness: процесс жив |
| GET | `/ready` | — | Readiness: БД и брокер доступны |
| GET | `/api/payments/{booking_id}` | JWT | Депозит по брони |
| POST | `/api/payments/{booking_id}/pay` | JWT | Оплатить депозит (тестовый токен карты) |
| GET | `/api/payments` | JWT | Мои платежи (admin: все) |

## Notification Service

Email-уведомления о регистрации, бронях и депозитах (асинхронно, по событиям RabbitMQ).

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/health` | — | Liveness: процесс жив |
| GET | `/ready` | — | Readiness: БД и брокер доступны |
| GET | `/api/notifications` | JWT | Мои уведомления (admin: all=true — все) |

## Формат ошибок

Все сервисы и gateway возвращают ошибки одинаково:

```json
{"error": {"code": "no_tables_available", "message": "No free table for this time", "request_id": "5c57…",
 "details": {"guests": 4, "starts_at": "2026-12-24T19:00:00", "max_guests": 4}}}
```

| HTTP | code (примеры) | Когда |
|---|---|---|
| 400 | `validation_error`, `phone_required`, `booking_in_past`, `outside_opening_hours`, `invalid_time`, `too_far_ahead` | неверные входные данные (в `details` — поля) |
| 401 | `unauthorized`, `invalid_token`, `token_expired`, `invalid_credentials` | нет/неверный/просроченный токен |
| 402 | `payment_declined` | депозит отклонён провайдером |
| 403 | `forbidden` | нет прав (не admin; /internal без токена) |
| 404 | `not_found`, `restaurant_not_found`, `booking_not_found`, `route_not_found` | ресурса нет (или он чужой) |
| 409 | `conflict`, `email_taken`, `no_tables_available`, `slug_taken`, `invalid_status` | конфликт состояния |
| 429 | `rate_limited` | превышен лимит запросов (заголовок `Retry-After`) |
| 500 | `internal_error` | непредвиденная ошибка (stack trace — только в логе) |
| 502 | `upstream_error` | другой сервис ответил 5xx |
| 503 | `service_unavailable`, `upstream_unavailable`, `database_error` | сервис / БД недоступны |
| 504 | `upstream_timeout`, `provider_timeout` | сервис / платёжный провайдер не ответил вовремя |
