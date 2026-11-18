"""Сквозные (end-to-end) тесты: вся система поднята (docker compose up), запросы идут только через API Gateway.

    pip install pytest httpx
    pytest tests/e2e -v                       # GATEWAY_URL=http://localhost:8000 по умолчанию

Проверяют сценарий бронирования целиком, включая асинхронную часть (RabbitMQ): профиль создаётся по событию,
платёж депозита — по событию, статус брони меняется по событию, письма приходят по событиям. Поэтому часть
проверок ждёт результата (wait_for) — это и есть eventual consistency.
Свободное время каждый тест находит сам (availability), поэтому тесты можно запускать повторно на той же базе.
Вход и регистрация ограничены 10 запросами в минуту с IP: тесты укладываются ровно в лимит.
Тест rate limiting — последний: после него вход с этого IP заблокирован до конца минуты."""
from __future__ import annotations

import os
import random
import time
import uuid
from datetime import date, timedelta

import httpx
import pytest

GW = os.environ.get("GATEWAY_URL", "http://localhost:8000")
ADMIN = (os.environ.get("ADMIN_EMAIL", "admin@example.com"), os.environ.get("ADMIN_PASSWORD", "Admin123!"))
DAY = date.today() + timedelta(days=random.randint(5, 50))     # день для броней этого прогона


def wait_for(fn, timeout: float = 15.0, step: float = 0.3):
    """Повторять fn, пока она не вернёт truthy (асинхронные события доходят не мгновенно)."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = fn()
        if last:
            return last
        time.sleep(step)
    raise AssertionError(f"condition not met in {timeout}s, last={last!r}")


@pytest.fixture(scope="session")
def api():
    with httpx.Client(base_url=GW, timeout=20.0) as c:
        wait_for(lambda: c.get("/api/status").status_code == 200, timeout=120, step=2)
        yield c


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register_and_login(api, name="Test Guest") -> dict:
    email = f"guest-{uuid.uuid4().hex[:8]}@example.com"
    r = api.post("/api/auth/register", json={"email": email, "password": "Secret123!", "full_name": name})
    assert r.status_code == 201, r.text
    t = api.post("/api/auth/login", json={"email": email, "password": "Secret123!"}).json()
    h = auth(t["access_token"])
    wait_for(lambda: api.get("/api/users/me", headers=h).status_code == 200)       # профиль — по событию
    return {"email": email, "headers": h, "tokens": t, "id": r.json()["id"]}


@pytest.fixture(scope="session")
def guest(api):
    g = register_and_login(api)
    r = api.patch("/api/users/me", headers=g["headers"], json={"phone": "+373 69 123456", "city": "Chisinau"})
    assert r.status_code == 200, r.text
    return g


@pytest.fixture(scope="session")
def admin(api):
    t = api.post("/api/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]}).json()
    return auth(t["access_token"])


def restaurant(api, slug: str) -> dict:
    items = api.get("/api/restaurants", params={"limit": 100}).json()["items"]
    return next(r for r in items if r["slug"] == slug)


def free_tables(api, rid: str, time_: str, guests: int = 2, day: date = DAY) -> int:
    slots = api.get(f"/api/restaurants/{rid}/availability", params={"date": day.isoformat(), "guests": guests}).json()
    return next((s["free_tables"] for s in slots["slots"] if s["time"] == time_), 0)


def free_slot(api, rid: str, guests: int = 2) -> str:
    """Первое свободное время на DAY (тесты не зависят от того, что забронировали до них)."""
    slots = api.get(f"/api/restaurants/{rid}/availability", params={"date": DAY.isoformat(), "guests": guests}).json()
    return next(s["time"] for s in slots["slots"] if s["free_tables"] > 0)


def book(api, headers, rid: str, time_: str, guests: int = 2, day: date = DAY, **extra) -> httpx.Response:
    return api.post("/api/bookings", headers=headers, json={
        "restaurant_id": rid, "starts_at": f"{day.isoformat()}T{time_}:00", "guests": guests, **extra})


def new_booking(api, g, slug="casa-veche", guests=2) -> dict:
    r = restaurant(api, slug)
    resp = book(api, g["headers"], r["id"], free_slot(api, r["id"], guests), guests)
    assert resp.status_code == 201, resp.text
    return resp.json()


# ── инфраструктура ──────────────────────────────────────────────────────────────────────────────────
def test_all_services_ready(api):
    s = api.get("/api/status").json()
    assert s["status"] == "ok"
    assert set(s["services"]) == {"auth", "user", "restaurant", "booking", "payment", "notification"}


def test_request_id_is_returned_and_propagated(api):
    r = api.get("/api/restaurants", headers={"X-Request-ID": "e2e-trace-123"})
    assert r.headers["X-Request-ID"] == "e2e-trace-123"


def test_internal_endpoints_are_not_exposed(api, guest):
    r = api.get(f"/internal/users/{guest['id']}", headers=guest["headers"])
    assert r.status_code == 404 and r.json()["error"]["code"] == "route_not_found"


# ── auth ────────────────────────────────────────────────────────────────────────────────────────────
def test_register_validation_and_duplicates(api, guest):
    r = api.post("/api/auth/register", json={"email": "not-an-email", "password": "1", "full_name": ""})
    assert r.status_code == 400
    assert {d["field"] for d in r.json()["error"]["details"]} == {"email", "password", "full_name"}
    r = api.post("/api/auth/register", json={"email": guest["email"], "password": "Secret123!", "full_name": "X"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"


def test_wrong_password_and_missing_token(api, guest):
    assert api.post("/api/auth/login", json={"email": guest["email"], "password": "wrong"}).status_code == 401
    r = api.get("/api/bookings")
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    r = api.get("/api/bookings", headers=auth("garbage.token.value"))
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_token"


def test_refresh_token_rotation(api, guest):
    rt = guest["tokens"]["refresh_token"]
    r = api.post("/api/auth/refresh", json={"refresh_token": rt})
    assert r.status_code == 200
    assert api.post("/api/auth/refresh", json={"refresh_token": rt}).status_code == 401   # одноразовый


def test_guest_is_not_admin(api, guest):
    assert api.get("/api/auth/users", headers=guest["headers"]).status_code == 403
    r = api.post("/api/restaurants", headers=guest["headers"], json={
        "slug": "hack", "name": "Hack", "cuisine": "x", "city": "c", "address": "a", "deposit_per_guest": "0"})
    assert r.status_code == 403


# ── рестораны ───────────────────────────────────────────────────────────────────────────────────────
def test_restaurants_are_public_and_filterable(api):
    r = api.get("/api/restaurants", params={"cuisine": "italian"})
    assert r.status_code == 200 and [x["slug"] for x in r.json()["items"]] == ["trattoria-roma"]
    big = api.get("/api/restaurants", params={"guests": 8}).json()["items"]
    assert big and all(x["max_guests"] >= 8 for x in big)
    assert api.get(f"/api/restaurants/{uuid.uuid4()}").status_code == 404
    rid = restaurant(api, "casa-veche")["id"]
    a = api.get(f"/api/restaurants/{rid}/availability", params={"date": DAY.isoformat(), "guests": 2})
    assert a.status_code == 200 and a.json()["slots"][0]["time"] == "10:00"


# ── бронь и депозит ─────────────────────────────────────────────────────────────────────────────────
def test_booking_requires_phone(api):
    g = register_and_login(api, "No Phone")
    rid = restaurant(api, "casa-veche")["id"]
    r = book(api, g["headers"], rid, "19:00")
    assert r.status_code == 400 and r.json()["error"]["code"] == "phone_required"


def test_booking_validation(api, guest):
    chef = restaurant(api, "chefs-table")
    r = book(api, guest["headers"], chef["id"], "19:00", guests=6)                # столик только на 4
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_tables_available"
    r = book(api, guest["headers"], chef["id"], "19:00", day=date.today() - timedelta(days=1))
    assert r.status_code == 400 and r.json()["error"]["code"] == "booking_in_past"
    r = book(api, guest["headers"], chef["id"], "10:00")                          # ресторан открывается в 18:00
    assert r.status_code == 400 and r.json()["error"]["code"] == "outside_opening_hours"
    r = book(api, guest["headers"], str(uuid.uuid4()), "19:00")
    assert r.status_code == 404 and r.json()["error"]["code"] == "restaurant_not_found"


def test_table_cannot_be_double_booked(api, guest):
    chef = restaurant(api, "chefs-table")                                         # единственный столик
    t = free_slot(api, chef["id"])
    assert book(api, guest["headers"], chef["id"], t).status_code == 201
    r = book(api, guest["headers"], chef["id"], t)                                # вторая бронь на то же время
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_tables_available"
    assert free_tables(api, chef["id"], t) == 0


def test_happy_path_deposit_paid_and_notified(api, guest, admin):
    casa = restaurant(api, "casa-veche")
    t = free_slot(api, casa["id"], 3)
    before = free_tables(api, casa["id"], t, 3)
    r = book(api, guest["headers"], casa["id"], t, 3, comment="день рождения")
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["status"] == "pending_deposit" and b["guests"] == 3 and b["comment"] == "день рождения"
    assert float(b["deposit"]) == pytest.approx(3 * float(casa["deposit_per_guest"]))
    assert free_tables(api, casa["id"], t, 3) == before - 1                       # столик удержан

    # платёж депозита создаётся асинхронно по booking.created
    pay = wait_for(lambda: (x := api.get(f"/api/payments/{b['id']}", headers=guest["headers"])).status_code == 200
                   and x.json())
    assert pay["status"] == "pending" and pay["amount"] == b["deposit"]
    r = api.post(f"/api/payments/{b['id']}/pay", headers=guest["headers"], json={"card_token": "tok_visa"})
    assert r.status_code == 200 and r.json()["status"] == "succeeded"
    assert api.post(f"/api/payments/{b['id']}/pay", headers=guest["headers"],
                    json={"card_token": "tok_visa"}).status_code == 409               # двойная оплата невозможна

    # booking-service узнаёт об оплате из payment.succeeded
    wait_for(lambda: api.get(f"/api/bookings/{b['id']}", headers=guest["headers"]).json()["status"] == "confirmed")
    summary = api.get(f"/api/bookings/{b['id']}/summary", headers=guest["headers"]).json()   # aggregation в gateway
    assert summary["booking"]["status"] == "confirmed" and summary["payment"]["status"] == "succeeded"

    # гость пришёл — отмечает администратор
    r = api.patch(f"/api/bookings/{b['id']}/status", headers=admin, json={"status": "seated"})
    assert r.status_code == 200 and r.json()["status"] == "seated"
    r = api.patch(f"/api/bookings/{b['id']}/status", headers=admin, json={"status": "seated"})
    assert r.status_code == 409

    # письма: регистрация, бронь, подтверждение, гость в зале
    def types():
        return {n["type"] for n in api.get("/api/notifications", headers=guest["headers"]).json()}
    wait_for(lambda: {"user.registered", "booking.created", "booking.confirmed", "booking.seated"} <= types())


def test_declined_deposit_cancels_booking_and_frees_table(api, guest):
    casa = restaurant(api, "casa-veche")
    t = free_slot(api, casa["id"])
    before = free_tables(api, casa["id"], t)
    b = book(api, guest["headers"], casa["id"], t).json()
    assert free_tables(api, casa["id"], t) == before - 1
    r = api.post(f"/api/payments/{b['id']}/pay", headers=guest["headers"], json={"card_token": "tok_declined"})
    assert r.status_code == 402 and r.json()["error"]["details"]["reason"] == "card_declined"
    wait_for(lambda: api.get(f"/api/bookings/{b['id']}", headers=guest["headers"]).json()["status"] == "cancelled")
    wait_for(lambda: free_tables(api, casa["id"], t) == before)                   # столик освобождён (saga)


def test_guest_cancel_frees_table(api, guest):
    roma = restaurant(api, "trattoria-roma")
    t = free_slot(api, roma["id"], 4)
    before = free_tables(api, roma["id"], t, 4)
    b = book(api, guest["headers"], roma["id"], t, 4).json()
    r = api.post(f"/api/bookings/{b['id']}/cancel", headers=guest["headers"])
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    wait_for(lambda: free_tables(api, roma["id"], t, 4) == before)
    wait_for(lambda: api.get(f"/api/payments/{b['id']}", headers=guest["headers"]).json()["status"] == "cancelled")
    assert api.post(f"/api/payments/{b['id']}/pay", headers=guest["headers"],
                    json={"card_token": "tok_visa"}).status_code == 409


def test_payment_provider_timeout(api, guest):
    b = new_booking(api, guest, "sakura-bar")
    wait_for(lambda: api.get(f"/api/payments/{b['id']}", headers=guest["headers"]).status_code == 200)
    r = api.post(f"/api/payments/{b['id']}/pay", headers=guest["headers"], json={"card_token": "tok_timeout"})
    assert r.status_code == 504 and r.json()["error"]["code"] == "provider_timeout"
    assert api.get(f"/api/payments/{b['id']}", headers=guest["headers"]).json()["status"] == "pending"   # можно повторить


def test_other_users_booking_is_hidden(api, guest):
    b = new_booking(api, guest, "nistru-steakhouse")
    stranger = register_and_login(api, "Stranger")
    assert api.get(f"/api/bookings/{b['id']}", headers=stranger["headers"]).status_code == 404
    assert api.post(f"/api/bookings/{b['id']}/cancel", headers=stranger["headers"]).status_code == 404


def test_admin_adds_restaurant_and_table(api, admin):
    slug = f"e2e-{uuid.uuid4().hex[:6]}"
    r = api.post("/api/restaurants", headers=admin, json={
        "slug": slug, "name": "E2E Bistro", "cuisine": "french", "city": "Chisinau", "address": "Test 1",
        "deposit_per_guest": "70.00", "open_hour": 12, "close_hour": 22})
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert api.post(f"/api/restaurants/{rid}/tables", headers=admin, json={"code": "T1", "seats": 4}).status_code == 201
    assert api.get(f"/api/restaurants/{rid}").json()["max_guests"] == 4
    assert api.post("/api/restaurants", headers=admin, json={**r.json(), "slug": slug}).status_code == 409


# ── rate limiting (последним!) ──────────────────────────────────────────────────────────────────────
def test_login_rate_limited(api):
    codes = [api.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"}).status_code
             for _ in range(15)]
    assert 429 in codes
    r = api.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"})
    assert r.status_code == 429 and "Retry-After" in r.headers
