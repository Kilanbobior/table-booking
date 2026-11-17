import uuid

import respx

from booking_common.testing import deliver, flush_events, headers

UID = str(uuid.uuid4())
BOOKINGS = "http://localhost:8004"


def new_booking(c, total="150.00"):
    bid = str(uuid.uuid4())
    deliver(c, "booking.created", {"booking_id": bid, "user_id": UID, "email": "a@example.com", "deposit": total,
                                 "currency": "MDL", "status": "pending_deposit"})
    return bid


def pay(c, bid, tok="tok_visa", user=UID):
    return c.post(f"/api/payments/{bid}/pay", headers=headers(user), json={"card_token": tok})


def test_payment_created_from_event(client):
    bid = new_booking(client)
    p = client.get(f"/api/payments/{bid}", headers=headers(UID)).json()
    assert p["status"] == "pending" and p["amount"] == "150.00"


def test_successful_payment(client):
    bid = new_booking(client)
    r = pay(client, bid)
    assert r.status_code == 200 and r.json()["status"] == "succeeded" and r.json()["provider_ref"].startswith("ch_")
    assert pay(client, bid).status_code == 409                                    # повторная оплата
    assert any(e["type"] == "payment.succeeded" and e["data"]["booking_id"] == bid for e in flush_events(client))


def test_declined_payment(client):
    bid = new_booking(client)
    r = pay(client, bid, "tok_declined")
    assert r.status_code == 402 and r.json()["error"]["details"]["reason"] == "card_declined"
    assert client.get(f"/api/payments/{bid}", headers=headers(UID)).json()["status"] == "failed"
    ev = [e for e in flush_events(client) if e["type"] == "payment.failed"]
    assert ev and ev[0]["data"]["reason"] == "card_declined"


def test_amount_limit(client):
    bid = new_booking(client, total="250000.00")
    assert pay(client, bid).json()["error"]["details"]["reason"] == "amount_limit_exceeded"


def test_provider_timeout_keeps_payment_pending(client, monkeypatch):
    monkeypatch.setattr(client.app.state.settings, "provider_timeout_s", 0.5)
    bid = new_booking(client)
    r = pay(client, bid, "tok_timeout")
    assert r.status_code == 504 and r.json()["error"]["code"] == "provider_timeout"
    assert client.get(f"/api/payments/{bid}", headers=headers(UID)).json()["status"] == "pending"
    assert pay(client, bid).status_code == 200                                    # повтор проходит


def test_cancelled_booking_cannot_be_paid(client):
    bid = new_booking(client)
    deliver(client, "booking.cancelled", {"booking_id": bid, "reason": "customer"})
    assert pay(client, bid).status_code == 409


def test_foreign_payment_hidden(client):
    bid = new_booking(client)
    assert pay(client, bid, user=str(uuid.uuid4())).status_code == 404


def test_fallback_to_booking_service_when_event_not_yet_arrived(client):
    bid = str(uuid.uuid4())
    with respx.mock() as m:
        m.get(f"{BOOKINGS}/internal/bookings/{bid}").respond(200, json={
            "id": bid, "user_id": UID, "status": "pending_deposit", "deposit": "99.00", "currency": "MDL"})
        r = client.get(f"/api/payments/{bid}", headers=headers(UID))
    assert r.status_code == 200 and r.json()["amount"] == "99.00"
    deliver(client, "booking.created", {"booking_id": bid, "user_id": UID, "deposit": "99.00", "currency": "MDL"})
    assert len(client.get("/api/payments", headers=headers(UID)).json()) == 1      # событие не создало дубль


def test_unknown_booking(client):
    bid = str(uuid.uuid4())
    with respx.mock() as m:
        m.get(f"{BOOKINGS}/internal/bookings/{bid}").respond(404, json={"error": {"code": "booking_not_found", "message": "x"}})
        r = client.get(f"/api/payments/{bid}", headers=headers(UID))
    assert r.status_code == 404


def test_invalid_card_token(client):
    bid = new_booking(client)
    assert pay(client, bid, "4111111111111111").status_code == 400                # номера карт не принимаются


def test_cancel_before_created_is_not_revived(client):
    """booking.cancelled может прийти раньше booking.created (параллельная обработка очереди)."""
    bid = str(uuid.uuid4())
    data = {"booking_id": bid, "user_id": UID, "email": "a@example.com", "deposit": "50.00", "currency": "MDL"}
    deliver(client, "booking.cancelled", {**data, "reason": "customer"})
    deliver(client, "booking.created", {**data, "status": "pending_deposit"})
    assert client.get(f"/api/payments/{bid}", headers=headers(UID)).json()["status"] == "cancelled"
    assert pay(client, bid).status_code == 409
