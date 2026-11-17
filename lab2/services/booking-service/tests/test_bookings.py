import json
import uuid

import httpx
import pytest
import respx

from booking_common.testing import deliver, flush_events, headers

UID = str(uuid.uuid4())
RID = str(uuid.uuid4())
USERS = "http://localhost:8002"
RESTAURANTS = "http://localhost:8003"
PROFILE = {"user_id": UID, "email": "ann@example.com", "full_name": "Ann", "phone": "+373 69 123456",
           "city": "Chisinau", "preferences": "у окна",
           "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:00Z"}


def holds(request):
    body = json.loads(request.content)
    return httpx.Response(201, json={
        "booking_id": body["booking_id"], "restaurant_id": RID, "restaurant_name": "Casa Veche",
        "table_id": str(uuid.uuid4()), "table_code": "T3", "seats": 4, "zone": "hall", "starts_at": body["starts_at"],
        "ends_at": body["starts_at"][:11] + "21:00:00", "guests": body["guests"],
        "deposit": f"{50 * body['guests']}.00", "currency": "MDL"})


@pytest.fixture
def deps():
    with respx.mock(assert_all_called=False) as m:
        m.get(f"{USERS}/internal/users/{UID}").respond(200, json=PROFILE)
        m.post(f"{RESTAURANTS}/internal/holds").mock(side_effect=holds)
        m.post(url__regex=rf"{RESTAURANTS}/internal/holds/.+/release").respond(200, json={})
        yield m


def create(c, guests=3, comment=None):
    return c.post("/api/bookings", headers=headers(UID), json={
        "restaurant_id": RID, "starts_at": "2030-06-01T19:00:00", "guests": guests, "comment": comment})


def test_create_booking_snapshot_and_event(client, deps):
    r = create(client)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["status"] == "pending_deposit" and b["deposit"] == "150.00" and b["table_code"] == "T3"
    assert b["restaurant_name"] == "Casa Veche" and b["phone"] == "+373 69 123456"
    assert b["comment"] == "у окна"                                              # пожелания из профиля
    sent = deps.calls[0].request
    assert sent.headers["X-Internal-Token"] and sent.headers["X-Request-ID"]     # трассировка и доступ к /internal
    ev = [e for e in flush_events(client) if e["type"] == "booking.created"]
    assert ev[0]["data"]["booking_id"] == b["id"] and ev[0]["data"]["starts_at"] == "2030-06-01T19:00"


def test_comment_overrides_preferences(client, deps):
    assert create(client, comment="день рождения").json()["comment"] == "день рождения"


def test_phone_required(client, deps):
    deps.get(f"{USERS}/internal/users/{UID}").respond(200, json={**PROFILE, "phone": None})
    r = create(client)
    assert r.status_code == 400 and r.json()["error"]["code"] == "phone_required"


def test_no_tables_passed_through(client, deps):
    deps.post(f"{RESTAURANTS}/internal/holds").respond(409, json={"error": {
        "code": "no_tables_available", "message": "No free table", "details": {"guests": 12, "max_guests": 10}}})
    r = create(client, 12)
    assert r.status_code == 409 and r.json()["error"]["details"]["max_guests"] == 10


def test_restaurant_service_down_gives_503(client, deps):
    deps.post(f"{RESTAURANTS}/internal/holds").mock(side_effect=httpx.ConnectError("refused"))
    r = create(client)
    assert r.status_code == 503 and r.json()["error"]["code"] == "upstream_unavailable"
    assert client.get("/api/bookings", headers=headers(UID)).json() == []        # бронь не создана


def test_user_service_timeout_gives_504_after_retries(client, deps):
    route = deps.get(f"{USERS}/internal/users/{UID}").mock(side_effect=httpx.ReadTimeout("slow"))
    r = create(client)
    assert r.status_code == 504 and r.json()["error"]["code"] == "upstream_timeout"
    assert route.call_count == 3                                                 # GET повторяется (идемпотентный)


def test_payment_events_drive_status(client, deps):
    ok = create(client).json()
    deliver(client, "payment.succeeded", {"booking_id": ok["id"], "payment_id": "p1"})
    assert client.get(f"/api/bookings/{ok['id']}", headers=headers(UID)).json()["status"] == "confirmed"
    failed = create(client).json()
    deliver(client, "payment.failed", {"booking_id": failed["id"], "payment_id": "p2", "reason": "card_declined"})
    b = client.get(f"/api/bookings/{failed['id']}", headers=headers(UID)).json()
    assert b["status"] == "cancelled" and b["cancel_reason"] == "payment_failed"
    types = [e["type"] for e in flush_events(client)]
    assert "booking.confirmed" in types and "booking.cancelled" in types


def test_cancel_and_transitions(client, deps):
    b = create(client).json()
    assert client.post(f"/api/bookings/{b['id']}/cancel", headers=headers()).status_code == 404     # чужая
    assert client.post(f"/api/bookings/{b['id']}/cancel", headers=headers(UID)).json()["status"] == "cancelled"
    assert client.post(f"/api/bookings/{b['id']}/cancel", headers=headers(UID)).status_code == 409
    admin = headers(role="admin")
    assert client.patch(f"/api/bookings/{b['id']}/status", headers=admin, json={"status": "seated"}).status_code == 409
    b2 = create(client).json()
    deliver(client, "payment.succeeded", {"booking_id": b2["id"], "payment_id": "p"})
    assert client.patch(f"/api/bookings/{b2['id']}/status", headers=headers(UID), json={"status": "seated"}).status_code == 403
    assert client.patch(f"/api/bookings/{b2['id']}/status", headers=admin, json={"status": "seated"}).json()["status"] == "seated"
    assert client.patch(f"/api/bookings/{b2['id']}/status", headers=admin, json={"status": "completed"}).status_code == 200


def test_list_own_vs_all(client, deps):
    create(client)
    assert len(client.get("/api/bookings", headers=headers(UID)).json()) == 1
    assert client.get("/api/bookings", headers=headers()).json() == []
    assert len(client.get("/api/bookings", params={"all": True}, headers=headers(role="admin")).json()) == 1


def test_validation(client, deps):
    r = client.post("/api/bookings", headers=headers(UID), json={"restaurant_id": "x", "starts_at": "tomorrow",
                                                                 "guests": 0})
    assert r.status_code == 400 and len(r.json()["error"]["details"]) == 3
