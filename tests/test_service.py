import logging

from app import main, seed
from app.database import SessionLocal
from app.models import Patient, User, VisitNote
from sqlalchemy import create_engine, func, select


def test_health(api):
    response = api.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_reports_database_outage(api, monkeypatch):
    monkeypatch.setattr(main, "engine", create_engine("sqlite:////missing-folder/none.db"))
    assert api.get("/health").status_code == 503


def test_cors_allows_only_the_client(api):
    allowed = api.get("/health", headers={"Origin": "http://localhost:5500"})
    other = api.get("/health", headers={"Origin": "http://evil.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert "access-control-allow-origin" not in other.headers


def test_log_matches_response_without_patient_name(api, clinician, caplog):
    with caplog.at_level(logging.INFO, logger="patients.api"):
        response = api.get("/patients?q=Amelia", headers=clinician)
    messages = [r.getMessage() for r in caplog.records if r.name == "patients.api"]
    assert response.headers["x-request-id"] in messages[0]
    assert "Amelia" not in messages[0]


def test_seed_can_run_twice(monkeypatch):
    monkeypatch.setenv("SEED_ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "seed-admin-password")
    monkeypatch.setenv("SEED_CLINICIAN_PASSWORD", "seed-clinician-password")
    seed.seed()
    seed.seed()
    with SessionLocal() as db:
        counts = [
            db.scalar(select(func.count()).select_from(table))
            for table in (User, Patient, VisitNote)
        ]
    assert counts == [3, 5, 5]
