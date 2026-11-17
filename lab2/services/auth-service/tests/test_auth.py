import jwt

from app.crypto import hash_password, verify_password
from booking_common.testing import flush_events

USER = {"email": "Ann@Example.com", "password": "Secret123!", "full_name": "Ann"}


def login(c, email="ann@example.com", password="Secret123!"):
    return c.post("/api/auth/login", json={"email": email, "password": password})


def test_password_hash_is_salted_and_verifiable():
    h1, h2 = hash_password("Secret123!"), hash_password("Secret123!")
    assert h1 != h2 and h1.startswith("pbkdf2_sha256$")
    assert verify_password("Secret123!", h1) and not verify_password("wrong", h1)
    assert not verify_password("x", "garbage")


def test_register_publishes_event_and_normalizes_email(client):
    r = client.post("/api/auth/register", json=USER)
    assert r.status_code == 201
    assert r.json()["email"] == "ann@example.com" and r.json()["role"] == "customer"
    ev = [e for e in flush_events(client) if e["type"] == "user.registered" and e["data"]["email"] == "ann@example.com"]
    assert ev and ev[0]["data"]["full_name"] == "Ann" and ev[0]["producer"] == "auth-service"


def test_register_validation_and_duplicate(client):
    r = client.post("/api/auth/register", json={"email": "nope", "password": "short", "full_name": ""})
    assert r.status_code == 400
    body = r.json()["error"]
    assert body["code"] == "validation_error" and body["request_id"]
    assert {d["field"] for d in body["details"]} == {"email", "password", "full_name"}
    client.post("/api/auth/register", json=USER)
    r = client.post("/api/auth/register", json={**USER, "email": "ann@example.com"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"


def test_login_issues_rs256_token_with_claims(client):
    client.post("/api/auth/register", json=USER)
    t = login(client).json()
    hdr = jwt.get_unverified_header(t["access_token"])
    claims = jwt.decode(t["access_token"], options={"verify_signature": False})
    assert hdr["alg"] == "RS256" and hdr["kid"]
    assert claims["email"] == "ann@example.com" and claims["role"] == "customer" and claims["aud"] == "booking"
    keys = client.get("/api/auth/public-key").json()["keys"]
    pub = next(k["public_key"] for k in keys if k["kid"] == hdr["kid"])
    jwt.decode(t["access_token"], pub, algorithms=["RS256"], audience="booking")      # подпись верна


def test_login_wrong_password_and_unknown_email(client):
    client.post("/api/auth/register", json=USER)
    for r in (login(client, password="bad"), login(client, email="ghost@example.com")):
        assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_credentials"


def test_me_requires_valid_token(client):
    client.post("/api/auth/register", json=USER)
    t = login(client).json()["access_token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {t}"}).json()["email"] == "ann@example.com"
    assert client.get("/api/auth/me").status_code == 401
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {t[:-4]}abcd"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_token"


def test_refresh_rotation_and_logout(client):
    client.post("/api/auth/register", json=USER)
    t = login(client).json()
    r = client.post("/api/auth/refresh", json={"refresh_token": t["refresh_token"]})
    assert r.status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": t["refresh_token"]}).status_code == 401
    new = r.json()["refresh_token"]
    assert client.post("/api/auth/logout", json={"refresh_token": new}).status_code == 204
    assert client.post("/api/auth/refresh", json={"refresh_token": new}).status_code == 401


def test_admin_seeded_and_role_management(client):
    admin = login(client, "admin@example.com", "Admin123!").json()["access_token"]
    client.post("/api/auth/register", json=USER)
    user = login(client).json()["access_token"]
    assert client.get("/api/auth/users", headers={"Authorization": f"Bearer {user}"}).status_code == 403
    accounts = client.get("/api/auth/users", headers={"Authorization": f"Bearer {admin}"}).json()
    ann = next(a for a in accounts if a["email"] == "ann@example.com")
    r = client.patch(f"/api/auth/users/{ann['id']}/role", json={"role": "admin"},
                     headers={"Authorization": f"Bearer {admin}"})
    assert r.status_code == 200 and r.json()["role"] == "admin"


def test_health_and_ready(client):
    assert client.get("/health").json() == {"status": "ok", "service": "auth-service"}
    r = client.get("/ready")
    assert r.status_code == 200 and r.json()["checks"] == {"database": "ok", "broker": "ok"}
    assert "X-Request-ID" in r.headers
