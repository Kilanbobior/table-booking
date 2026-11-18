# Каталог событий (RabbitMQ)

Exchange `tablebooking.events` (тип **topic**, durable). Routing key = тип события. У каждого сервиса-подписчика своя
durable-очередь `<service>.events`, привязанная только к нужным ему типам, и dead-letter очередь
`<service>.events.dlq` для сообщений, которые не удалось обработать за 3 попытки.

Конверт (одинаковый для всех событий):

```json
{
  "event_id": "9f1c…",                 // уникальный id — по нему потребитель отбрасывает повторы
  "type": "booking.created",
  "occurred_at": "2026-11-17T10:18:47.639+00:00",
  "producer": "booking-service",
  "request_id": "2ddb17a4…",           // id исходного HTTP-запроса — трассировка через все сервисы
  "data": { … }
}
```

| Событие | Публикует | Подписчики → что делают | data |
|---|---|---|---|
| `user.registered` | auth-service | user-service → создаёт профиль; notification-service → запоминает получателя, письмо «Добро пожаловать» | `user_id, email, full_name, role` |
| `user.profile_updated` | user-service | notification-service → обновляет имя/email получателя | `user_id, email, full_name` |
| `booking.created` | booking-service | payment-service → создаёт платёж депозита `pending`; notification-service → письмо «столик удержан» | `booking_id, user_id, email, full_name, status, restaurant_id, restaurant_name, table_code, guests, starts_at, deposit, currency` |
| `payment.succeeded` | payment-service | booking-service → статус `confirmed`, публикует `booking.confirmed` | `payment_id, booking_id, user_id, amount, currency, status` |
| `payment.failed` | payment-service | booking-service → статус `cancelled`, публикует `booking.cancelled`; notification-service → письмо | `… , reason` (`card_declined`, `insufficient_funds`, `amount_limit_exceeded`) |
| `booking.confirmed` | booking-service | restaurant-service → удержание `confirmed`; notification-service → письмо «бронь подтверждена» | `booking_id, …, payment_id` |
| `booking.cancelled` | booking-service | restaurant-service → освобождает столик; payment-service → отменяет `pending`-платёж; notification-service → письмо (если отменил гость) | `booking_id, …, reason` (`customer` / `payment_failed`) |
| `booking.seated` | booking-service | notification-service → письмо «добро пожаловать» | `booking_id, …` |
| `booking.completed` | booking-service | notification-service → письмо «спасибо за визит» | `booking_id, …` |
| `restaurant.deposit_changed` | restaurant-service | — (задел: аналитика, уведомления об изменении условий) | `restaurant_id, old_deposit, new_deposit` |

## Порядок событий

Сообщения одной очереди обрабатываются параллельно (prefetch 10), поэтому `booking.cancelled` может прийти в
payment-service раньше `booking.created`. Обработчики от порядка не зависят: если отмена пришла первой, платёж
сразу создаётся отменённым, и опоздавшее `booking.created` его не «оживит». Если два события одновременно
вставляют одну строку, проигравшее не теряется: обработчик видит конфликт уникального ключа и отдаёт событие на
повтор (`booking_common/outbox.py`, `idempotent_handler`).

## Гарантии доставки

* **Publisher:** transactional outbox — событие пишется в таблицу `outbox` в той же транзакции, что и данные,
  и публикуется фоновой задачей. Если RabbitMQ недоступен, события копятся и уходят после восстановления.
  Сообщения persistent, канал с publisher confirms.
* **Consumer:** ручной `ack` после успешной обработки; ошибка → повтор с задержкой (до 3 попыток) → DLQ.
  Обработка идемпотентна: `event_id` записывается в `processed_events` в той же транзакции, что и изменения,
  повторно доставленное событие пропускается.
* Итог — **at-least-once доставка + идемпотентные потребители = эффект exactly-once**.
