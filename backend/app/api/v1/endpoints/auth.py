import os
from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.catalog_access import (
    COOKIE, MANAGE_USERS, NO_STORE, SESSION_SECONDS, admin_session, catalog_permissions,
    check_login_limit, current_user, end_session, get_access_db, resolve_branch,
    require_admin_header, start_session, verify_password,
)
from app.api.v1.user_registration import NewUser, register_user
from app.database.connection import get_db
from app.database.models.user import User

class AuthRoute(APIRoute):
    def get_route_handler(self):
        handle = super().get_route_handler()

        async def without_credentials_in_errors(request: Request):
            try:
                return await handle(request)
            except RequestValidationError:
                raise HTTPException(422, "Invalid authentication request", headers=NO_STORE) from None

        return without_credentials_in_errors


router = APIRouter(route_class=AuthRoute)


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: SecretStr = Field(min_length=1, max_length=256)


def secure_cookie() -> bool:
    return os.getenv("KIKI_LOCAL_HTTP") != "1"


@router.post("/login", dependencies=[Depends(require_admin_header)])
def login(
    credentials: Credentials, request: Request, response: Response,
    db: Session = Depends(get_access_db),
):
    check_login_limit()
    user = db.scalar(select(User).where(func.lower(User.username) == credentials.username.strip().lower()))
    valid = verify_password(credentials.password.get_secret_value(), user.password_hash if user else "")
    if not valid or user is None or not user.is_active:
        raise HTTPException(401, "Invalid credentials", headers=NO_STORE)

    access = admin_session(db, user)
    token = start_session(user.id, request.cookies.get(COOKIE, ""))
    response.set_cookie(
        COOKIE, token, max_age=SESSION_SECONDS, path="/",
        secure=secure_cookie(), httponly=True, samesite="strict",
    )
    response.headers.update(NO_STORE)
    return access


@router.get("/session")
def session(user: User = Depends(current_user), db: Session = Depends(get_access_db)):
    return admin_session(db, user)


@router.post("/logout", status_code=204, dependencies=[Depends(require_admin_header)])
def logout(request: Request, response: Response):
    end_session(request.cookies.get(COOKIE, ""))
    response.delete_cookie(COOKIE, path="/", secure=secure_cookie(), httponly=True, samesite="strict")
    response.headers.update(NO_STORE)


class Registration(NewUser):
    branch_id: Optional[UUID] = None
    role: Literal["manager", "supervisor", "cashier", "waiter", "kitchen", "bartender", "inventory"]


@router.post("/users", status_code=201, dependencies=[Depends(require_admin_header)])
def create_user(
    data: Registration, response: Response,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    response.headers.update(NO_STORE)
    with db.begin():
        branch = resolve_branch(db, data.branch_id)
        if MANAGE_USERS not in catalog_permissions(db, user.id, branch):
            raise HTTPException(403, "User registration denied", headers=NO_STORE)
        return register_user(db, data, data.role, user.id, branch.id)
