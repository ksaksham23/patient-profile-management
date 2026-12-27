"""Add fictional demonstration data: python -m app.seed

Safe to run repeatedly. Existing accounts and patients are left unchanged.
"""

import os
from datetime import date

from sqlalchemy import select

from .database import SessionLocal
from .init_db import create_tables
from .models import Patient, User, VisitNote
from .schemas import UserIn
from .security import hasher

PATIENTS = [
    ("MRN-1001", "Amelia Hart", date(1984, 3, 12), "female", "A+", "Penicillin"),
    ("MRN-1002", "Tomasz Nowak", date(1957, 11, 2), "male", "O-", None),
    ("MRN-1003", "Grace Adeyemi", date(1996, 7, 25), "female", "B+", "Latex, peanuts"),
    ("MRN-1004", "Oliver Bennett", date(2015, 1, 30), "male", "AB+", None),
    ("MRN-1005", "Mei Lin", date(1971, 9, 8), "female", "O+", "Ibuprofen"),
]


def seed() -> None:
    create_tables()
    admin_email = os.environ["SEED_ADMIN_EMAIL"]
    admin_password = os.environ["SEED_ADMIN_PASSWORD"]
    clinician_password = os.environ["SEED_CLINICIAN_PASSWORD"]
    accounts = [
        (admin_email, "Morgan Admin", admin_password, "admin"),
        ("dr.shah@example.com", "Dr Priya Shah", clinician_password, "clinician"),
        ("dr.evans@example.com", "Dr Rhys Evans", clinician_password, "clinician"),
    ]
    with SessionLocal.begin() as db:
        for email, name, password, role in accounts:
            # Reuses the API's validation, so a weak seed password is refused.
            account = UserIn(email=email, full_name=name, password=password, role=role)
            if db.scalar(select(User).where(User.email == account.email)) is None:
                db.add(
                    User(
                        email=account.email,
                        full_name=account.full_name,
                        password_hash=hasher.hash(password),
                        role=role,
                    )
                )
        db.flush()
        author = db.scalar(select(User).where(User.email == "dr.shah@example.com"))
        for mrn, name, born, gender, blood_group, allergies in PATIENTS:
            if db.scalar(select(Patient).where(Patient.mrn == mrn)) is None:
                patient = Patient(
                    mrn=mrn,
                    full_name=name,
                    date_of_birth=born,
                    gender=gender,
                    blood_group=blood_group,
                    allergies=allergies,
                    phone="020 7946 0" + mrn[-3:],
                )
                db.add(patient)
                db.flush()
                db.add(
                    VisitNote(
                        patient_id=patient.id,
                        author_id=author.id,
                        summary="Registered at the clinic. Details confirmed.",
                    )
                )


if __name__ == "__main__":
    seed()
    print("Demonstration data ready")
