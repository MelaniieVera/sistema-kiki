import os
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.catalog_access import (
    COOKIE, MANAGE, MANAGE_USERS, NO_STORE, SESSION_SECONDS, VIEW, catalog_permissions,
    check_login_limit, current_catalog_access, end_session, get_access_db,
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

    permissions = catalog_permissions(db, user.id)
    if VIEW not in permissions:
        raise HTTPException(403, "Catalog access denied", headers=NO_STORE)
    token = start_session(user.id, request.cookies.get(COOKIE, ""))
    response.set_cookie(
        COOKIE, token, max_age=SESSION_SECONDS, path="/",
        secure=secure_cookie(), httponly=True, samesite="strict",
    )
    response.headers.update(NO_STORE)
    return {
        "username": user.username,
        "can_manage": MANAGE in permissions,
        "can_register": MANAGE_USERS in permissions,
    }


@router.get("/session")
def session(access: dict = Depends(current_catalog_access)):
    return {key: access[key] for key in ("username", "can_manage", "can_register")}


@router.post("/logout", status_code=204, dependencies=[Depends(require_admin_header)])
def logout(request: Request, response: Response):
    end_session(request.cookies.get(COOKIE, ""))
    response.delete_cookie(COOKIE, path="/", secure=secure_cookie(), httponly=True, samesite="strict")
    response.headers.update(NO_STORE)


class Registration(NewUser):
    role: Literal["manager", "supervisor", "cashier", "waiter", "kitchen", "bartender", "inventory"]


@router.post("/users", status_code=201, dependencies=[Depends(require_admin_header)])
def create_user(
    data: Registration, response: Response,
    access: dict = Depends(current_catalog_access),
    db: Session = Depends(get_db),
):
    if not access["can_register"]:
        raise HTTPException(403, "User registration denied", headers=NO_STORE)
    response.headers.update(NO_STORE)
    with db.begin():
        return register_user(db, data, data.role, access["user_id"])
