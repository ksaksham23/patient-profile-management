from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..models import User
from ..schemas import LoginIn, LoginOut, UserIn, UserOut
from ..security import DUMMY_HASH, AdminUser, DbSession, create_token, hasher, verify_password

router = APIRouter(tags=["accounts"])


@router.post("/auth/login", response_model=LoginOut)
def login(body: LoginIn, db: DbSession):
    user = db.scalar(select(User).where(User.email == body.email))
    valid = verify_password(user.password_hash if user else DUMMY_HASH, body.password)
    if user is None or not valid:
        raise HTTPException(401, "Email or password is incorrect")
    return LoginOut(access_token=create_token(user.id), role=user.role, full_name=user.full_name)


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(body: UserIn, db: DbSession, _admin: AdminUser):
    user = User(
        email=body.email,
        full_name=body.full_name,
        password_hash=hasher.hash(body.password),
        role=body.role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists") from None
    return user
