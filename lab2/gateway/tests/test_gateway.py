import os
import sys
from pathlib import Path

os.environ.update(RATE_LIMIT_ENABLED="false", LOG_LEVEL="WARNING", AUTH_SERVICE_URL="http://auth.test",
                  BOOKING_SERVICE_URL="http://booking.test", PAYMENT_SERVICE_URL="http://payment.test",
                  RESTAURANT_SERVICE_URL="http://restaurant.test")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402
import pytest  # noqa: E402
import respx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from booking_common.testing import headers, use_test_keys  # noqa: E402


class MemoryLimiter:
    def __init__(self):
        self.counts = {}

    async def hit(self, key, limit):
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key] <= limit, limit - self.counts[key]

    @staticmethod
    def retry_after():
        return 42

    async def ping(self): ...
    async def start(self): ...
    async def close(self): ...


@pytest.fixture
def gw():
    use_test_keys(main.app)
    with TestClient(main.app) as c:
        main.app.state.limiter = MemoryLimiter()
        with respx.mock(assert_all_called=False) as m:
            yield c, m


def test_routing_table():
    assert main.resolve("/api/restaurants/1") == "restaurant" and main.resolve("/api/cuisines") == "restaurant"
    assert main.resolve("/api/bookings") == "booking" and main.resolve("/api/bookingsX") is None
    assert main.resolve("/internal/users/1") is None
    assert main.is_public("GET", "/api/restaurants/1") and not main.is_public("POST", "/api/restaurants")
    assert main.is_public("POST", "/api/auth/login") and not main.is_public("GET", "/api/auth/me")


def test_public_route_proxied_with_request_id(gw):
    c, m = gw
    route = m.get("http://restaurant.test/api/restaurants").respond(200, json={"items": []})
    r = c.get("/api/restaurants", params={"search": "sushi"}, headers={"X-Request-ID": "trace-1"})
    assert r.status_code == 200 and r.headers["X-Request-ID"] == "trace-1"
    sent = route.calls[0].request
    assert sent.url.params["search"] == "sushi" and sent.headers["X-Request-ID"] == "trace-1"


def test_protected_route_requires_valid_token(gw):
    c, m = gw
    m.get("http://booking.test/api/bookings").respond(200, json=[])
    assert c.get("/api/bookings").status_code == 401
    assert c.get("/api/bookings", headers={"Authorization": "Bearer nope"}).json()["error"]["code"] == "invalid_token"
    r = c.get("/api/bookings", headers={**headers("u1", role="admin"), "X-User-Role": "hacker"})
    assert r.status_code == 200
    assert m.calls[-1].request.headers["X-User-Id"] == "u1" and m.calls[-1].request.headers["X-User-Role"] == "admin"


def test_internal_and_unknown_paths_blocked(gw):
    c, _ = gw
    for p in ("/internal/users/1", "/api/unknown", "/"):
        r = c.get(p, headers=headers())
        assert r.status_code == 404 and r.json()["error"]["code"] == "route_not_found"


def test_upstream_down_and_timeout(gw):
    c, m = gw
    m.get("http://restaurant.test/api/restaurants").mock(side_effect=httpx.ConnectError("refused"))
    r = c.get("/api/restaurants")
    assert r.status_code == 503 and r.json()["error"]["code"] == "service_unavailable"
    m.get("http://restaurant.test/api/cuisines").mock(side_effect=httpx.ReadTimeout("slow"))
    assert c.get("/api/cuisines").status_code == 504


def test_upstream_errors_passed_through(gw):
    c, m = gw
    m.get(url__regex=r"http://restaurant.test/api/restaurants/.+").respond(
        404, json={"error": {"code": "restaurant_not_found", "message": "Restaurant not found"}})
    r = c.get("/api/restaurants/abc")
    assert r.status_code == 404 and r.json()["error"]["code"] == "restaurant_not_found"


def test_rate_limit_login(gw):
    c, m = gw
    m.post("http://auth.test/api/auth/login").respond(401, json={"error": {"code": "invalid_credentials"}})
    codes = [c.post("/api/auth/login", json={}).status_code for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]
    r = c.post("/api/auth/login", json={})
    assert r.headers["Retry-After"] == "42" and r.headers["X-RateLimit-Remaining"] == "0"


def test_booking_summary_aggregation_and_partial_failure(gw):
    c, m = gw
    m.get("http://booking.test/api/bookings/o1").respond(200, json={"id": "o1", "status": "confirmed"})
    pay = m.get("http://payment.test/api/payments/o1").respond(200, json={"status": "succeeded"})
    r = c.get("/api/bookings/o1/summary", headers=headers())
    assert r.json() == {"booking": {"id": "o1", "status": "confirmed"}, "payment": {"status": "succeeded"}, "warnings": []}
    pay.mock(side_effect=httpx.ConnectError("down"))
    r = c.get("/api/bookings/o1/summary", headers=headers())
    assert r.status_code == 200 and r.json()["payment"] is None and r.json()["warnings"]


def test_docs_page_lists_all_services(gw):
    c, _ = gw
    html = c.get("/docs").text
    for s in ("auth", "user", "restaurant", "booking", "payment", "notification"):
        assert f"/openapi/{s}.json" in html
