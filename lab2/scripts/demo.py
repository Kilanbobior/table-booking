"""Демонстрация TableBook через API Gateway — сценарий бронирования столика по шагам (для защиты).

    docker compose up -d
    python scripts/demo.py                 # только стандартная библиотека Python, ничего ставить не нужно

Параллельно откройте: http://localhost:15672 (RabbitMQ, tablebook / tablebook_pass) и http://localhost:8025 (письма)."""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta

GW = os.environ.get("GATEWAY_URL", "http://localhost:8000")
if os.name == "nt":
    os.system("")                                   # включить цвета в консоли Windows
    sys.stdout.reconfigure(encoding="utf-8")
CYAN, GREEN, YELLOW, RED, GRAY, END = "\033[96m", "\033[92m", "\033[93m", "\033[91m", "\033[90m", "\033[0m"


def api(method: str, path: str, body=None, token: str | None = None) -> tuple[int, object]:
    req = urllib.request.Request(GW + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, json.loads(raw) if raw else None


def step(n: int, text: str) -> None:
    print(f"\n{CYAN}[{n}] {text}{END}")


def say(text: str, color: str = "") -> None:
    print(f"   {color}{text}{END if color else ''}")


def wait_for(what: str, fn, timeout: float = 20):
    end = time.time() + timeout
    while time.time() < end:
        v = fn()
        if v:
            say(f"ok: {what}", GREEN)
            return v
        time.sleep(0.4)
    say(f"не дождались: {what}", RED)


def restaurant(slug: str) -> dict:
    return next(r for r in api("GET", "/api/restaurants?limit=100")[1]["items"] if r["slug"] == slug)


def slots(rid: str, day: date, guests: int = 2) -> list[dict]:
    return api("GET", f"/api/restaurants/{rid}/availability?date={day.isoformat()}&guests={guests}")[1]["slots"]


def free_slot(rid: str, guests: int = 2) -> tuple[date, str]:
    """Ближайшее свободное время, начиная с завтра (демо можно запускать много раз)."""
    for d in range(1, 40):
        day = date.today() + timedelta(days=d)
        for s in slots(rid, day, guests):
            if s["free_tables"]:
                return day, s["time"]
    sys.exit("Нет свободного времени на 40 дней вперёд")


def free_at(rid: str, day: date, t: str, guests: int = 2) -> int:
    return next((s["free_tables"] for s in slots(rid, day, guests) if s["time"] == t), 0)


def book(rid: str, day: date, t: str, guests: int, token: str, comment: str | None = None):
    return api("POST", "/api/bookings", {"restaurant_id": rid, "starts_at": f"{day.isoformat()}T{t}:00",
                                         "guests": guests, "comment": comment}, token)


def main() -> None:
    step(1, "Состояние всех сервисов (gateway опрашивает /ready каждого)")
    code, s = api("GET", "/api/status")
    if code not in (200, 503):
        sys.exit(f"Gateway {GW} не отвечает — запустите: docker compose up -d")
    for name, v in s["services"].items():
        say(f"{name:13s} {v['status']}", GREEN if v["status"] == "ready" else RED)

    step(2, "Регистрация (auth-service) → событие user.registered → профиль (user-service) и письмо (notification)")
    email = f"demo-{uuid.uuid4().hex[:6]}@example.com"
    code, r = api("POST", "/api/auth/register", {"email": email, "password": "Secret123!", "full_name": "Demo Guest"})
    if code == 429:
        sys.exit("Сработал rate limit на регистрацию/вход (10 в минуту с одного IP) — подождите минуту и повторите.")
    say(f"{code} id={r['id']} email={email}")
    code, r = api("POST", "/api/auth/register", {"email": email, "password": "Secret123!", "full_name": "Demo Guest"})
    say(f"повторная регистрация: {code} {r['error']['code']}", YELLOW)
    code, r = api("POST", "/api/auth/register", {"email": "not-an-email", "password": "1", "full_name": ""})
    say(f"неверные данные: {code} {r['error']['code']}, поля: {[d['field'] for d in r['error']['details']]}", YELLOW)

    step(3, "Вход → JWT (RS256, подписан auth-service)")
    tok = api("POST", "/api/auth/login", {"email": email, "password": "Secret123!"})[1]
    T = tok["access_token"]
    say(f"access_token: {T[:40]}…  (живёт {tok['expires_in']} с)")
    code, r = api("GET", "/api/bookings")
    say(f"без токена: {code} {r['error']['code']}", YELLOW)

    step(4, "Профиль создан асинхронно; добавляем телефон для связи с рестораном (user-service)")
    wait_for("профиль создан по событию", lambda: api("GET", "/api/users/me", token=T)[0] == 200)
    _, p = api("PATCH", "/api/users/me", {"phone": "+373 69 123456", "city": "Chisinau", "preferences": "у окна"}, T)
    say(f"телефон: {p['phone']}, пожелания: {p['preferences']}")

    step(5, "Рестораны и свободное время (restaurant-service, публичный)")
    for it in api("GET", "/api/restaurants")[1]["items"]:
        say(f"{it['name']:20s} {it['cuisine']:9s} {it['open_hour']:02d}–{it['close_hour'] % 24:02d}  "
            f"до {it['max_guests']:2d} гостей  депозит {it['deposit_per_guest']:>7} {it['currency']}/гость")
    casa = restaurant("casa-veche")
    day, t = free_slot(casa["id"], 3)
    free = [f"{x['time']}({x['free_tables']})" for x in slots(casa["id"], day, 3)][:8]
    say(f"Casa Veche, {day:%d.%m}, 3 гостя — время(свободных столиков): {' '.join(free)} …", GRAY)

    step(6, "Бронь: booking-service → user-service (телефон, REST) → restaurant-service (столик, REST) → booking.created")
    before = free_at(casa["id"], day, t, 3)
    _, b = book(casa["id"], day, t, 3, T, "день рождения")
    say(f"бронь {b['id']}: {b['status']}, {b['restaurant_name']}, столик {b['table_code']}, "
        f"{day:%d.%m} {t}, депозит {b['deposit']} {b['currency']}")
    say(f"свободных столиков на {t}: {before} → {free_at(casa['id'], day, t, 3)} (столик удержан)")
    chef = restaurant("chefs-table")
    cday, ct = free_slot(chef["id"])
    code, _ = book(chef["id"], cday, ct, 2, T)
    say(f"Chef's Table (в зале один столик) {cday:%d.%m} {ct}: {code}")
    code, r = book(chef["id"], cday, ct, 2, T)
    say(f"то же время ещё раз: {code} {r['error']['code']}", YELLOW)
    code, r = book(chef["id"], cday, ct, 6, T)
    say(f"компания из 6 за столом на 4: {code} {r['error']['code']}", YELLOW)

    step(7, "Депозит (платёж создан payment-service по событию booking.created)")
    wait_for("платёж создан", lambda: api("GET", f"/api/payments/{b['id']}", token=T)[0] == 200)
    _, pay = api("POST", f"/api/payments/{b['id']}/pay", {"card_token": "tok_visa"}, T)
    say(f"оплата: {pay['status']} ref={pay['provider_ref']}")
    wait_for("бронь подтверждена (payment.succeeded → booking-service)",
             lambda: api("GET", f"/api/bookings/{b['id']}", token=T)[1]["status"] == "confirmed")
    summary = api("GET", f"/api/bookings/{b['id']}/summary", token=T)[1]
    say(f"агрегация в gateway: бронь={summary['booking']['status']}, депозит={summary['payment']['status']}")

    step(8, "Депозит отклонён → бронь отменена → столик освободился (saga через события)")
    roma = restaurant("trattoria-roma")
    rday, rt = free_slot(roma["id"], 4)
    was = free_at(roma["id"], rday, rt, 4)
    _, b2 = book(roma["id"], rday, rt, 4, T)
    say(f"Trattoria Roma {rday:%d.%m} {rt}: свободных столиков {was} → {free_at(roma['id'], rday, rt, 4)}")
    wait_for("платёж создан", lambda: api("GET", f"/api/payments/{b2['id']}", token=T)[0] == 200)
    code, r = api("POST", f"/api/payments/{b2['id']}/pay", {"card_token": "tok_declined"}, T)
    say(f"оплата: {code} {r['error']['code']} ({r['error']['details']['reason']})", YELLOW)
    wait_for("бронь отменена", lambda: api("GET", f"/api/bookings/{b2['id']}", token=T)[1]["status"] == "cancelled")
    wait_for(f"столик снова свободен ({was})", lambda: free_at(roma["id"], rday, rt, 4) == was)

    step(9, "Гость пришёл — отмечает администратор ресторана")
    A = api("POST", "/api/auth/login", {"email": os.environ.get("ADMIN_EMAIL", "admin@example.com"),
                                        "password": os.environ.get("ADMIN_PASSWORD", "Admin123!")})[1]["access_token"]
    code, r = api("PATCH", f"/api/bookings/{b['id']}/status", {"status": "seated"}, T)
    say(f"гость пытается сам: {code} {r['error']['code']}", YELLOW)
    _, seated = api("PATCH", f"/api/bookings/{b['id']}/status", {"status": "seated"}, A)
    say(f"админ: {seated['status']}")

    step(10, "Уведомления гостя (notification-service, все — по событиям)")
    time.sleep(1)
    for n in sorted(api("GET", "/api/notifications", token=T)[1], key=lambda n: n["created_at"]):
        say(f"{n['type']:18s} {n['subject']}")

    print(f"\n{GREEN}Готово. Сайт: http://localhost:3000   Письма: http://localhost:8025   "
          f"Очереди: http://localhost:15672   API: {GW}/docs{END}")


if __name__ == "__main__":
    main()
