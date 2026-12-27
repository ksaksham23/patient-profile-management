from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import utc_now
from ..models import AuditEvent, Patient, User, VisitNote
from ..schemas import (
    AuditOut,
    BloodGroup,
    NoteIn,
    NoteOut,
    PatientIn,
    PatientOut,
    PatientPage,
)
from ..security import AdminUser, CurrentUser, DbSession

router = APIRouter(prefix="/patients", tags=["patients"])

MAX_INT = 2_147_483_647  # PostgreSQL INTEGER limit
PatientId = Annotated[int, Path(ge=1, le=MAX_INT)]


def get_active_patient(db: Session, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.archived_at is not None:
        raise HTTPException(404, "Patient not found")
    return patient


def record(db: Session, user: User, patient: Patient, action: str) -> None:
    """Add an audit row to the open transaction, so it saves or fails with the change."""
    db.add(AuditEvent(user_id=user.id, patient_id=patient.id, action=action))


def flush_patient(db: Session) -> None:
    # The database constraint decides, so two simultaneous requests cannot both succeed.
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A patient with this MRN already exists") from None


@router.get("", response_model=PatientPage)
def list_patients(
    db: DbSession,
    user: CurrentUser,
    q: Annotated[str, Query(max_length=120, pattern=r"^[^\x00]*$")] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_INT)] = 0,
    blood_group: BloodGroup | None = None,
    has_allergies: bool | None = None,
    archived: bool = False,
):
    if archived and user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    state = Patient.archived_at.is_not(None) if archived else Patient.archived_at.is_(None)
    matches = select(Patient).where(state)
    if blood_group:
        matches = matches.where(Patient.blood_group == blood_group)
    if has_allergies is not None:
        recorded = Patient.allergies
        matches = matches.where(recorded.is_not(None) if has_allergies else recorded.is_(None))
    if term := q.strip():
        matches = matches.where(
            or_(
                Patient.full_name.icontains(term, autoescape=True),
                Patient.mrn.icontains(term, autoescape=True),
            )
        )
    total = db.scalar(select(func.count()).select_from(matches.subquery()))
    page = matches.order_by(Patient.full_name, Patient.id).limit(limit).offset(offset)
    return {"items": db.scalars(page).all(), "total": total}


@router.post("", response_model=PatientOut, status_code=201)
def create_patient(body: PatientIn, db: DbSession, user: CurrentUser):
    patient = Patient(**body.model_dump())
    db.add(patient)
    flush_patient(db)
    record(db, user, patient, "create")
    db.commit()
    return patient


@router.get("/{patient_id}", response_model=PatientOut)
def read_patient(patient_id: PatientId, db: DbSession, user: CurrentUser):
    patient = get_active_patient(db, patient_id)
    record(db, user, patient, "view")
    db.commit()
    return patient


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(patient_id: PatientId, body: PatientIn, db: DbSession, user: CurrentUser):
    patient = get_active_patient(db, patient_id)
    for field, value in body.model_dump().items():
        setattr(patient, field, value)
    flush_patient(db)
    record(db, user, patient, "update")
    db.commit()
    return patient


@router.delete("/{patient_id}", status_code=204)
def archive_patient(patient_id: PatientId, db: DbSession, admin: AdminUser):
    patient = get_active_patient(db, patient_id)
    patient.archived_at = utc_now()
    record(db, admin, patient, "archive")
    db.commit()


# Notes are append-only: there are deliberately no edit or delete routes.
@router.post("/{patient_id}/notes", response_model=NoteOut, status_code=201)
def add_note(patient_id: PatientId, body: NoteIn, db: DbSession, user: CurrentUser):
    patient = get_active_patient(db, patient_id)
    note = VisitNote(patient_id=patient.id, author=user, **body.model_dump())
    db.add(note)
    record(db, user, patient, "add_note")
    db.commit()
    return note


@router.get("/{patient_id}/notes", response_model=list[NoteOut])
def list_notes(patient_id: PatientId, db: DbSession, user: CurrentUser):
    patient = get_active_patient(db, patient_id)
    notes = db.scalars(
        select(VisitNote)
        .where(VisitNote.patient_id == patient.id)
        .order_by(VisitNote.created_at, VisitNote.id)
    ).all()
    record(db, user, patient, "view_notes")
    db.commit()
    return notes


@router.get("/{patient_id}/audit", response_model=list[AuditOut])
def list_audit(patient_id: PatientId, db: DbSession, _admin: AdminUser):
    # Archived patients are included, otherwise nobody could see who archived one.
    if db.get(Patient, patient_id) is None:
        raise HTTPException(404, "Patient not found")
    return db.scalars(
        select(AuditEvent)
        .where(AuditEvent.patient_id == patient_id)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
        .limit(100)
    ).all()
