"""Tests use a temporary SQLite file, or PostgreSQL when TEST_DATABASE_URL is set."""

import os
import tempfile

database_url = os.environ.get("TEST_DATABASE_URL")
if database_url and "test" not in database_url.rsplit("/", 1)[-1]:
    raise RuntimeError("TEST_DATABASE_URL must name a test database: its tables are dropped")
os.environ["DATABASE_URL"] = database_url or f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:5500"

import pytest  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.security import create_token, hasher  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

PASSWORD = "correct-horse-battery"
PASSWORD_HASH = hasher.hash(PASSWORD)


@pytest.fixture(autouse=True)
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@pytest.fixture
def api():
    return TestClient(app)


def headers_for(role):
    with SessionLocal.begin() as db:
        user = User(
            email=f"{role}@example.com",
            full_name=f"Test {role}",
            password_hash=PASSWORD_HASH,
            role=role,
        )
        db.add(user)
        db.flush()
        return {"Authorization": f"Bearer {create_token(user.id)}"}


@pytest.fixture
def admin():
    return headers_for("admin")


@pytest.fixture
def clinician():
    return headers_for("clinician")


@pytest.fixture
def patient_data():
    return {"mrn": "MRN-1", "full_name": "Amelia Hart", "date_of_birth": "1984-03-12"}


@pytest.fixture
def patient(api, clinician, patient_data):
    response = api.post("/patients", json=patient_data, headers=clinician)
    assert response.status_code == 201
    return response.json()
