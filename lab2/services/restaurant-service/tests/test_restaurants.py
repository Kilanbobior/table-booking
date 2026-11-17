import uuid
from datetime import date, datetime, timedelta

from booking_common.testing import deliver, flush_events, headers

ADMIN = headers(role="admin")
TOMORROW = date.today() + timedelta(days=1)


def at(hour, minute=0, day=TOMORROW):
    return datetime(day.year, day.month, day.day, hour, minute).isoformat()


def internal(c):
    return {"X-Internal-Token": c.app.state.settings.internal_token}


def restaurant(c, slug):
    return next(r for r in c.get("/api/restaurants", params={"limit": 100}).json()["items"] if r["slug"] == slug)


def hold(c, rid, starts_at, guests=2, booking_id=None):
    return c.post("/internal/holds", headers=internal(c), json={
        "booking_id": str(booking_id or uuid.uuid4()), "restaurant_id": rid, "starts_at": starts_at, "guests": guests})


def free(c, rid, time, guests=2):
    slots = c.get(f"/api/restaurants/{rid}/availability", params={"date": TOMORROW.isoformat(), "guests": guests}).json()
    return next(s["free_tables"] for s in slots["slots"] if s["time"] == time)


def test_catalog_seeded_and_filters(client):
    page = client.get("/api/restaurants").json()
    assert page["total"] == 5
    assert client.get("/api/restaurants", params={"cuisine": "italian"}).json()["total"] == 1
    assert client.get("/api/restaurants", params={"search": "sakura"}).json()["total"] == 1
    big = client.get("/api/restaurants", params={"guests": 8}).json()["items"]
    assert {r["slug"] for r in big} == {"trattoria-roma", "nistru-steakhouse"} and all(r["max_guests"] >= 8 for r in big)
    assert "japanese" in client.get("/api/cuisines").json()
    assert client.get("/api/restaurants", params={"limit": 1000}).status_code == 400


def test_hold_picks_smallest_table_and_is_idempotent(client):
    r = restaurant(client, "casa-veche")
    bid = uuid.uuid4()
    res = hold(client, r["id"], at(19), guests=3, booking_id=bid)
    assert res.status_code == 201
    body = res.json()
    assert body["seats"] == 4 and body["table_code"] == "T3" and body["deposit"] == "150.00"
    assert body["ends_at"].startswith(at(21)[:16])                               # 2 часа
    again = hold(client, r["id"], at(19), guests=3, booking_id=bid)              # повтор (retry) — тот же столик
    assert again.status_code == 201 and again.json()["table_id"] == body["table_id"]


def test_table_not_double_booked(client):
    r = restaurant(client, "chefs-table")                                       # единственный столик
    assert hold(client, r["id"], at(19)).status_code == 201
    taken = hold(client, r["id"], at(20))                                        # пересекается с 19:00–21:00
    assert taken.status_code == 409 and taken.json()["error"]["code"] == "no_tables_available"
    assert hold(client, r["id"], at(21)).status_code == 201                      # стык — можно
    assert free(client, r["id"], "18:00") == 0 and free(client, r["id"], "19:30") == 0   # 18:00–20:00 тоже пересекается


def test_party_too_big(client):
    r = restaurant(client, "chefs-table")
    res = hold(client, r["id"], at(19), guests=6)
    assert res.status_code == 409 and res.json()["error"]["details"]["max_guests"] == 4


def test_validation_of_time(client):
    r = restaurant(client, "trattoria-roma")                                    # 12:00–23:00
    yesterday = date.today() - timedelta(days=1)
    assert hold(client, r["id"], at(19, day=yesterday)).json()["error"]["code"] == "booking_in_past"
    assert hold(client, r["id"], at(10)).json()["error"]["code"] == "outside_opening_hours"
    assert hold(client, r["id"], at(22)).json()["error"]["code"] == "outside_opening_hours"   # закончится в 24:00
    assert hold(client, r["id"], at(19, 15)).json()["error"]["code"] == "invalid_time"
    far = date.today() + timedelta(days=90)
    assert hold(client, r["id"], at(19, day=far)).json()["error"]["code"] == "too_far_ahead"
    assert hold(client, str(uuid.uuid4()), at(19)).status_code == 404


def test_booking_cancelled_event_frees_table(client):
    r = restaurant(client, "chefs-table")
    bid = uuid.uuid4()
    hold(client, r["id"], at(19), booking_id=bid)
    assert free(client, r["id"], "19:00") == 0
    deliver(client, "booking.cancelled", {"booking_id": str(bid), "reason": "customer"})
    assert free(client, r["id"], "19:00") == 1
    assert hold(client, r["id"], at(19)).status_code == 201


def test_internal_requires_token(client):
    r = client.post("/internal/holds", json={"booking_id": str(uuid.uuid4())})
    assert r.status_code == 403


def test_admin_crud_and_deposit_event(client):
    body = {"slug": "new-place", "name": "New Place", "cuisine": "Georgian", "city": "Chisinau",
            "address": "Main 1", "deposit_per_guest": "80.00", "open_hour": 12, "close_hour": 22}
    assert client.post("/api/restaurants", json=body, headers=headers()).status_code == 403
    assert client.post("/api/restaurants", json=body).status_code == 401
    r = client.post("/api/restaurants", json=body, headers=ADMIN)
    assert r.status_code == 201 and r.json()["cuisine"] == "georgian" and r.json()["max_guests"] == 0
    assert client.post("/api/restaurants", json=body, headers=ADMIN).status_code == 409
    bad = {**body, "slug": "bad-hours", "open_hour": 20, "close_hour": 10}
    assert client.post("/api/restaurants", json=bad, headers=ADMIN).status_code == 400
    rid = r.json()["id"]
    t = client.post(f"/api/restaurants/{rid}/tables", json={"code": "T1", "seats": 6}, headers=ADMIN)
    assert t.status_code == 201
    assert client.post(f"/api/restaurants/{rid}/tables", json={"code": "T1", "seats": 2}, headers=ADMIN).status_code == 409
    assert client.get(f"/api/restaurants/{rid}").json()["max_guests"] == 6
    r = client.patch(f"/api/restaurants/{rid}", json={"deposit_per_guest": "90.00"}, headers=ADMIN)
    assert r.json()["deposit_per_guest"] == "90.00"
    assert any(e["type"] == "restaurant.deposit_changed" for e in flush_events(client))
    assert client.delete(f"/api/restaurants/{rid}", headers=ADMIN).status_code == 204
    assert client.get(f"/api/restaurants/{rid}").status_code == 404


def test_negative_deposit_rejected(client):
    r = client.post("/api/restaurants", json={"slug": "n", "name": "N", "cuisine": "x", "city": "c", "address": "a",
                                               "deposit_per_guest": "-1"}, headers=ADMIN)
    assert r.status_code == 400
