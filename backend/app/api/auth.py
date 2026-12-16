from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.core.hardening import login_limiter
from app.core.security import create_token, hash_password, verify_password
from app.models import User
from app.schemas import Credentials, Token, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: Credentials, db: DB) -> User:
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "E-mail déjà utilisé")
    user = User(email=email, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    return user


@router.post("/login", response_model=Token)
def login(
    request: Request, form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DB
) -> Token:
    email = form.username.lower()
    ip = request.client.host if request.client else "inconnue"
    keys = (f"email:{email}", f"ip:{ip}")
    for key in keys:
        login_limiter.check(key)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(form.password, user.password_hash):
        for key in keys:
            login_limiter.fail(key)
        raise HTTPException(401, "Identifiants incorrects")
    login_limiter.reset(f"email:{email}")
    return Token(access_token=create_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> User:
    return user
