from .conftest import register


def test_register_login_me(client):
    r = client.post("/api/auth/register", json={"full_name": "  Asha   Patil ", "email": "ASHA@Example.com",
                                                "password": "Soil2026a", "phone": "+91 98765 43210"})
    assert r.status_code == 201
    body = r.json()
    assert body["farmer"]["full_name"] == "Asha Patil"
    assert body["farmer"]["email"] == "asha@example.com"
    assert "password" not in str(body["farmer"]).lower()
    assert "soil_session" in r.cookies

    r = client.post("/api/auth/login", json={"email": "asha@EXAMPLE.com", "password": "Soil2026a"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "asha@example.com"


def test_cookie_session_works(client):
    client.post("/api/auth/register", json={"full_name": "Cookie User", "email": "cookie@example.com", "password": "Soil2026a"})
    assert client.get("/api/auth/me").status_code == 200  # cookie set by register
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_duplicate_email(client):
    payload = {"full_name": "Dup", "email": "dup@example.com", "password": "Soil2026a"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    r = client.post("/api/auth/register", json={**payload, "email": "DUP@example.com"})
    assert r.status_code == 409


def test_register_validation_messages(client):
    r = client.post("/api/auth/register", json={"full_name": "A", "email": "not-an-email", "password": "password", "phone": "abc"})
    assert r.status_code == 422
    fields = {e["field"] for e in r.json()["errors"]}
    assert fields == {"full_name", "email", "password", "phone"}


def test_wrong_password_and_unknown_user(client):
    client.post("/api/auth/register", json={"full_name": "Pw", "email": "pw@example.com", "password": "Soil2026a"})
    assert client.post("/api/auth/login", json={"email": "pw@example.com", "password": "Wrong123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "Soil2026a"}).status_code == 401


def test_protected_endpoints_require_auth(client):
    client.cookies.clear()
    for path in ["/api/auth/me", "/api/soil-tests", "/api/images", "/api/dashboard/summary"]:
        assert client.get(path).status_code == 401
    assert client.get("/api/soil-tests", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_token_is_a_valid_jwt(client):
    """The access token is a standards-compliant JWT with the expected claims."""
    import jwt as pyjwt
    from backend.app.config import settings

    headers, farmer = register(client)
    token = headers["Authorization"].split()[1]
    assert token.count(".") == 2, "a JWT has three dot-separated parts"

    header = pyjwt.get_unverified_header(token)
    assert header["alg"] == "HS256" and header["typ"] == "JWT"

    claims = pyjwt.decode(token, settings.secret_key, algorithms=["HS256"])
    assert claims["sub"] == str(farmer["id"])
    assert claims["typ"] == "access"
    assert claims["exp"] > claims["iat"]
    assert len(claims["jti"]) == 32


def test_tampered_token_rejected(client):
    headers, _ = register(client)
    token = headers["Authorization"].split()[1]
    head, payload, sig = token.split(".")
    for bad_token in (
        f"{head}.{payload[:-2]}AA.{sig}",   # payload altered
        f"{head}.{payload}.{sig[:-2]}AA",   # signature altered
        f"{head}.{payload}",                # signature removed
        "not.a.jwt",
    ):
        r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_token}"})
        assert r.status_code == 401, bad_token


def test_unsigned_alg_none_token_rejected(client):
    """A token claiming "alg": "none" must not be accepted."""
    import jwt as pyjwt

    headers, farmer = register(client)
    forged = pyjwt.encode({"sub": str(farmer["id"]), "typ": "access",
                           "exp": 9999999999}, key="", algorithm="none")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_token_signed_with_another_key_rejected(client):
    import jwt as pyjwt

    headers, farmer = register(client)
    forged = pyjwt.encode({"sub": str(farmer["id"]), "typ": "access",
                           "exp": 9999999999}, key="a-different-secret", algorithm="HS256")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_expired_token_rejected(client, monkeypatch):
    from backend.app.config import settings
    from backend.app import security

    monkeypatch.setattr(settings, "token_expire_hours", -1)   # already expired
    headers, _ = register(client)
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_update_profile(client):
    headers, _ = register(client)
    r = client.put("/api/auth/me", headers=headers, json={"full_name": "New Name", "phone": "", "location": "Pune"})
    assert r.status_code == 200
    assert r.json()["full_name"] == "New Name" and r.json()["phone"] is None and r.json()["location"] == "Pune"
