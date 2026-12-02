from typing import Annotated, Optional
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, SecretStr, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.api.v1.catalog_access import NO_STORE, hash_password
from app.database.models.branch import Branch
from app.database.models.business import Business
from app.database.models.organization import Organization
from app.database.models.role import Role
from app.database.models.user import User
from app.database.models.user_branch_role import UserBranchRole


class NewUser(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-zA-Z0-9_.-]{3,50}$")]
    first_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    last_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    password: SecretStr = Field(min_length=15, max_length=256)


def register_user(db: Session, data: NewUser, role_code: str, actor_id: Optional[UUID] = None):
    assignment = db.execute(
        select(Branch, Role)
        .select_from(Branch)
        .join(Business, (Business.id == Branch.business_id)
              & (Business.organization_id == Branch.organization_id))
        .join(Organization, Organization.id == Branch.organization_id)
        .join(Role, Role.organization_id == Organization.id)
        .where(
            Organization.code == "grupo_kiki", Business.code == "kiki_sushi",
            Branch.code == "santa_rosa", Role.code == role_code,
            Organization.is_active.is_(True), Business.is_active.is_(True),
            Branch.is_active.is_(True), Role.is_active.is_(True),
        )
    ).one_or_none()
    if assignment is None:
        raise HTTPException(409, "Role unavailable in Santa Rosa", headers=NO_STORE)
    branch, role = assignment
    username = data.username.lower()
    user_id = db.scalar(
        insert(User).values(
            username=username, first_name=data.first_name, last_name=data.last_name,
            password_hash=hash_password(data.password.get_secret_value()),
        )
        .on_conflict_do_nothing(index_elements=[func.lower(User.username)])
        .returning(User.id)
    )
    if user_id is None:
        raise HTTPException(409, "Username already exists", headers=NO_STORE)
    db.add(UserBranchRole(
        user_id=user_id, organization_id=branch.organization_id, branch_id=branch.id,
        role_id=role.id, assigned_by_user_id=actor_id,
    ))
    db.flush()
    return {"username": username, "role": role.code}
