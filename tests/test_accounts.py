from datetime import timedelta

import jwt
import pytest
from app import security
from app.config import JWT_SECRET
from app.database import SessionLocal, utc_now
from app.models import User
from conftest import PASSWORD
from sqlalchemy import select

NEW_USER = {
    "email": "New@Example.com",
    "full_name": "New Person",
    "password": "a-long-password",
    "role": "clinician",
}


def test_login_returns_working_token(api, clinician):
    body = {"email": "Clinician@example.com", "password": PASSWORD}
    response = api.post("/auth/login", json=body)
    assert response.status_code == 200
    assert response.json()["role"] == "clinician"
    token = response.json()["access_token"]
    claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    assert claims["exp"] - claims["iat"] == 3600
    assert api.get("/patients", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_wrong_email_and_wrong_password_look_the_same(api, clinician):
    wrong_password = api.post(
        "/auth/login", json={"email": "clinician@example.com", "password": "nope"}
    )
    wrong_email = api.post("/auth/login", json={"email": "x@example.com", "password": PASSWORD})
    assert wrong_password.status_code == wrong_email.status_code == 401
    assert wrong_password.json() == wrong_email.json()


def test_validation_error_does_not_echo_password(api):
    response = api.post("/auth/login", json={"email": "bad", "password": "s3cret-value"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["field"] == "email"
    assert "s3cret-value" not in response.text


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/patients"),
        ("POST", "/patients"),
        ("GET", "/patients/1"),
        ("PUT", "/patients/1"),
        ("DELETE", "/patients/1"),
        ("GET", "/patients/1/notes"),
        ("POST", "/patients/1/notes"),
        ("GET", "/patients/1/audit"),
        ("POST", "/users"),
    ],
)
def test_every_private_route_needs_a_token(api, method, path):
    assert api.request(method, path).status_code == 401


def test_bad_tokens_are_refused(api, clinician, monkeypatch):
    now = utc_now()
    expired = {"sub": "1", "exp": now - timedelta(seconds=1)}
    valid = {"sub": "1", "exp": now + timedelta(hours=1)}
    tokens = [
        "garbage",
        jwt.encode(expired, JWT_SECRET, algorithm="HS256"),
        jwt.encode(valid, "a-different-secret-that-is-32-characters", algorithm="HS256"),
        jwt.encode(valid, None, algorithm="none"),
        security.create_token(9999),
    ]
    for token in tokens:
        response = api.get("/patients", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


def test_admin_creates_account_with_hashed_password(api, admin):
    response = api.post("/users", json=NEW_USER, headers=admin)
    assert response.status_code == 201
    assert response.json()["email"] == "new@example.com"
    assert "password" not in response.text
    with SessionLocal() as db:
        stored = db.scalar(select(User).where(User.email == "new@example.com")).password_hash
    assert stored.startswith("$argon2id$")
    login = {"email": NEW_USER["email"], "password": NEW_USER["password"]}
    assert api.post("/auth/login", json=login).status_code == 200


def test_clinician_cannot_create_account(api, clinician):
    assert api.post("/users", json=NEW_USER, headers=clinician).status_code == 403


def test_duplicate_email_is_refused(api, admin):
    api.post("/users", json=NEW_USER, headers=admin)
    duplicate = NEW_USER | {"email": "new@example.com"}
    assert api.post("/users", json=duplicate, headers=admin).status_code == 409


@pytest.mark.parametrize("change", [{"password": "short"}, {"role": "owner"}])
def test_invalid_account_is_refused(api, admin, change):
    response = api.post("/users", json=NEW_USER | change, headers=admin)
    assert response.status_code == 422
    assert response.json()["detail"][0]["field"] == next(iter(change))
