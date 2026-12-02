import os
from collections import deque
from hashlib import pbkdf2_hmac
from secrets import compare_digest, token_bytes, token_urlsafe
from threading import Lock
from time import monotonic
from uuid import UUID
from typing import Optional

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.database.models.branch import Branch
from app.database.models.business import Business
from app.database.models.organization import Organization
from app.database.models.permission import Permission
from app.database.models.role import Role
from app.database.models.role_permission import RolePermission
from app.database.models.user import User
from app.database.models.user_branch_role import UserBranchRole

COOKIE = "kiki_admin_session"
SESSION_SECONDS = 8 * 60 * 60
VIEW = "catalog.view"
MANAGE = "catalog.manage"
MANAGE_USERS = "user.manage"
NO_STORE = {"Cache-Control": "no-store"}
_lock = Lock()
_sessions: dict[str, tuple[UUID, float]] = {}
_login_attempts: deque[float] = deque()


def get_access_db():
    # Keep authorization reads outside the catalog endpoint's write transaction.
    with SessionLocal() as db:
        yield db


def derive_password(password: str, salt: bytes) -> bytes:
    return pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)


def hash_password(password: str) -> str:
    salt = token_bytes(16)
    return f"pbkdf2_sha256${salt.hex()}${derive_password(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    valid = False
    salt = bytes(16)
    expected = bytes(32)
    try:
        scheme, raw_salt, raw_digest = stored.split("$")
        candidate_salt, candidate_digest = bytes.fromhex(raw_salt), bytes.fromhex(raw_digest)
        if scheme == "pbkdf2_sha256" and len(candidate_salt) == 16 and len(candidate_digest) == 32:
            salt, expected = candidate_salt, candidate_digest
            valid = True
    except ValueError:
        pass
    matches = compare_digest(derive_password(password, salt), expected)
    return valid and matches


def check_login_limit():
    with _lock:
        now = monotonic()
        while _login_attempts and now - _login_attempts[0] >= 60:
            _login_attempts.popleft()
        if len(_login_attempts) >= 20:
            raise HTTPException(429, "Too many login attempts", headers={**NO_STORE, "Retry-After": "60"})
        _login_attempts.append(now)


def start_session(user_id: UUID, old_token: str) -> str:
    with _lock:
        now = monotonic()
        for token, (_, expires) in list(_sessions.items()):
            if expires <= now:
                del _sessions[token]
        _sessions.pop(old_token, None)
        token = token_urlsafe(32)
        _sessions[token] = (user_id, now + SESSION_SECONDS)
        return token


def end_session(token: str):
    with _lock:
        _sessions.pop(token, None)


def require_admin_header(request: Request):
    if request.headers.get("X-Kiki-Admin") != "1":
        raise HTTPException(403, "Missing admin request header", headers=NO_STORE)


def group_admin(user_id: UUID) -> bool:
    return bool(user_id and str(user_id) == os.getenv("KIKI_GROUP_ADMIN_USER_ID"))


def active_branches():
    return (
        select(Branch)
        .join(Business, (Business.id == Branch.business_id)
              & (Business.organization_id == Branch.organization_id))
        .join(Organization, Organization.id == Branch.organization_id)
        .where(Organization.code == "grupo_kiki", Organization.is_active.is_(True),
               Business.is_active.is_(True), Branch.is_active.is_(True))
    )


def resolve_branch(db: Session, branch_id: Optional[UUID] = None) -> Optional[Branch]:
    scope = active_branches()
    if branch_id is None:
        scope = scope.where(Business.code == "kiki_sushi", Branch.code == "santa_rosa")
    else:
        scope = scope.where(Branch.id == branch_id)
    return db.scalar(scope)


def catalog_permissions(db: Session, user_id: UUID, branch: Optional[Branch]) -> set[str]:
    if branch is None:
        return set()
    if group_admin(user_id):
        return {VIEW, MANAGE, MANAGE_USERS}
    return set(db.scalars(
        select(Permission.code)
        .select_from(UserBranchRole)
        .join(Role, (Role.id == UserBranchRole.role_id)
              & (Role.organization_id == UserBranchRole.organization_id))
        .join(RolePermission, (RolePermission.role_id == Role.id)
              & (RolePermission.organization_id == Role.organization_id))
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(Branch, (Branch.id == UserBranchRole.branch_id)
              & (Branch.organization_id == UserBranchRole.organization_id))
        .join(Business, (Business.id == Branch.business_id)
              & (Business.organization_id == Branch.organization_id))
        .join(Organization, Organization.id == Branch.organization_id)
        .where(
            UserBranchRole.user_id == user_id,
            UserBranchRole.revoked_at.is_(None),
            Role.is_active.is_(True),
            Permission.is_active.is_(True),
            Branch.is_active.is_(True),
            Business.is_active.is_(True),
            Organization.is_active.is_(True),
            Organization.code == "grupo_kiki",
            Branch.id == branch.id,
            Permission.code.in_((VIEW, MANAGE, MANAGE_USERS)),
        )
    ))


def current_user(
    request: Request, response: Response, db: Session = Depends(get_access_db),
):
    token = request.cookies.get(COOKIE, "")
    with _lock:
        session = _sessions.get(token)
        if session is not None and session[1] <= monotonic():
            del _sessions[token]
            session = None
    user = db.get(User, session[0]) if session else None
    if user is None or not user.is_active:
        raise HTTPException(401, "Authentication required", headers=NO_STORE)
    response.headers.update(NO_STORE)
    return user


def admin_session(db: Session, user: User) -> dict:
    branch = resolve_branch(db)
    permissions = catalog_permissions(db, user.id, branch)
    is_group_admin = group_admin(user.id)
    if not is_group_admin and VIEW not in permissions:
        assigned_branches = db.scalars(
            active_branches().join(UserBranchRole, UserBranchRole.branch_id == Branch.id)
            .where(UserBranchRole.user_id == user.id, UserBranchRole.revoked_at.is_(None))
            .order_by(Branch.name, Branch.id)
        ).unique().all()
        for candidate in assigned_branches:
            permissions = catalog_permissions(db, user.id, candidate)
            if VIEW in permissions:
                branch = candidate
                break
        else:
            raise HTTPException(403, "Catalog access denied", headers=NO_STORE)
    return {
        "username": user.username,
        "can_manage": is_group_admin or MANAGE in permissions,
        "can_register": is_group_admin or MANAGE_USERS in permissions,
        "is_group_admin": is_group_admin,
        "branch_id": branch.id if branch else None,
        "branch_name": branch.name if branch else None,
    }


def current_catalog_access(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_access_db),
):
    header = request.headers.get("X-Kiki-Branch")
    try:
        branch = resolve_branch(db, UUID(header) if header is not None else None)
    except ValueError:
        raise HTTPException(422, "Invalid branch", headers=NO_STORE) from None
    permissions = catalog_permissions(db, user.id, branch)
    if VIEW not in permissions:
        raise HTTPException(403, "Catalog access denied", headers=NO_STORE)
    return {
        "branch": branch,
        "can_manage": MANAGE in permissions,
        "is_group_admin": group_admin(user.id),
    }


def require_catalog_write(
    access: dict = Depends(current_catalog_access),
    _header: None = Depends(require_admin_header),
):
    if not access["can_manage"]:
        raise HTTPException(403, "Catalog access denied", headers=NO_STORE)
    return access


def require_shared_catalog_write(access: dict = Depends(require_catalog_write)):
    if not access["is_group_admin"]:
        raise HTTPException(403, "Shared catalog requires group administration", headers=NO_STORE)
    return access["branch"]
