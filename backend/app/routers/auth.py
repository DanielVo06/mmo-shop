from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_session
from app.limiter import LOGIN_LIMIT, limiter
from app.models import User
from app.security import (
    create_token, get_current_user, hash_password, new_api_key, verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class Credentials(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(min_length=8)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("password")
    @classmethod
    def bcrypt_limit(cls, v: str) -> str:
        if len(v.encode()) > 72:  # bcrypt chỉ nhận tối đa 72 byte
            raise ValueError("Mật khẩu tối đa 72 byte")
        return v


@router.post("/register", status_code=201)
def register(body: Credentials, session: Session = Depends(get_session)) -> dict:
    user = User(email=body.email, password_hash=hash_password(body.password), api_key=new_api_key())
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Email đã tồn tại")
    return {"id": user.id, "email": user.email, "api_key": user.api_key}


@router.post("/login")
@limiter.limit(LOGIN_LIMIT)
def login(request: Request, body: Credentials, session: Session = Depends(get_session)) -> dict:
    user = session.scalar(select(User).where(User.email == body.email))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Sai email hoặc mật khẩu")
    if not user.is_active:
        raise HTTPException(403, "Tài khoản đã bị khóa")
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> dict:
    return {"id": user.id, "email": user.email, "balance": user.balance, "role": user.role}
