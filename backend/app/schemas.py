from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)

from .database import utc_now


def reject_null_byte(value: str) -> str:
    if "\x00" in value:  # PostgreSQL text columns cannot store it
        raise ValueError("Contains an unsupported character")
    return value


def blank_to_none(value):
    return None if isinstance(value, str) and not value.strip() else value


def check_birth_date(value: date) -> date:
    if value > utc_now().date():
        raise ValueError("Date of birth cannot be in the future")
    if value.year < 1900:
        raise ValueError("Date of birth must be 1900 or later")
    return value


def text(max_length: int):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length),
        AfterValidator(reject_null_byte),
    ]


BlankIsNone = BeforeValidator(blank_to_none)
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Role = Literal["admin", "clinician"]
BloodGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


class LoginIn(BaseModel):
    email: Email
    password: str = Field(min_length=1, max_length=128)


class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role
    full_name: str


class UserIn(BaseModel):
    email: Email
    full_name: text(120)
    password: str = Field(min_length=10, max_length=128)
    role: Role


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: Role
    created_at: datetime


class PatientIn(BaseModel):
    mrn: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, to_upper=True, max_length=30, pattern=r"^[A-Za-z0-9-]+$"
        ),
    ]
    full_name: text(120)
    date_of_birth: Annotated[date, AfterValidator(check_birth_date)]
    gender: Annotated[Literal["female", "male", "other"] | None, BlankIsNone] = None
    phone: Annotated[text(30) | None, BlankIsNone] = None
    blood_group: Annotated[BloodGroup | None, BlankIsNone] = None
    allergies: Annotated[text(500) | None, BlankIsNone] = None
    emergency_contact: Annotated[text(200) | None, BlankIsNone] = None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mrn: str
    full_name: str
    date_of_birth: date
    gender: str | None
    phone: str | None
    blood_group: str | None
    allergies: str | None
    emergency_contact: str | None
    created_at: datetime
    updated_at: datetime


class PatientPage(BaseModel):
    items: list[PatientOut]
    total: int


class NoteIn(BaseModel):
    summary: text(5000)
    diagnosis: Annotated[text(300) | None, BlankIsNone] = None


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_name: str
    summary: str
    diagnosis: str | None
    created_at: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_name: str
    action: str
    created_at: datetime


class ActivityOut(BaseModel):
    """One audit event for the dashboard: no patient name and no clinical text."""

    user_name: str
    action: str
    mrn: str
    created_at: datetime


class StatsOut(BaseModel):
    active_patients: int
    archived_patients: int
    visit_notes: int
    blood_groups: dict[str, int]
    activity_last_7_days: dict[str, int]
    recent_activity: list[ActivityOut] | None
