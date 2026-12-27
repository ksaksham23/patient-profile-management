from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import func, select

from ..database import utc_now
from ..models import AuditEvent, Patient, User, VisitNote
from ..schemas import StatsOut
from ..security import CurrentUser, DbSession

router = APIRouter(tags=["stats"])


@router.get("/stats", response_model=StatsOut)
def read_stats(db: DbSession, user: CurrentUser):
    """Clinic totals. Only administrators see who did what, as with the audit trail."""
    active = Patient.archived_at.is_(None)
    count_patients = select(func.count()).select_from(Patient)
    blood_groups = db.execute(
        select(Patient.blood_group, func.count())
        .where(active, Patient.blood_group.is_not(None))
        .group_by(Patient.blood_group)
    ).all()
    week = db.execute(
        select(AuditEvent.action, func.count())
        .where(AuditEvent.created_at >= utc_now() - timedelta(days=7))
        .group_by(AuditEvent.action)
        .order_by(AuditEvent.action)
    ).all()

    recent = None
    if user.role == "admin":
        recent = (
            db.execute(
                select(
                    User.full_name.label("user_name"),
                    AuditEvent.action,
                    Patient.mrn,
                    AuditEvent.created_at,
                )
                .join(User, User.id == AuditEvent.user_id)
                .join(Patient, Patient.id == AuditEvent.patient_id)
                .order_by(AuditEvent.id.desc())
                .limit(10)
            )
            .mappings()
            .all()
        )

    return {
        "active_patients": db.scalar(count_patients.where(active)),
        "archived_patients": db.scalar(count_patients.where(Patient.archived_at.is_not(None))),
        "visit_notes": db.scalar(select(func.count()).select_from(VisitNote)),
        "blood_groups": dict(blood_groups),
        "activity_last_7_days": dict(week),
        "recent_activity": recent,
    }
