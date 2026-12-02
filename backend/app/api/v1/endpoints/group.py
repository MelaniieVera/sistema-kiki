from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.api.v1.catalog_access import active_branches, current_user, group_admin, require_admin_header
from app.database.connection import get_db
from app.database.models.branch import Branch
from app.database.models.business import Business
from app.database.models.organization import Organization
from app.database.models.user import User

router = APIRouter()


def require_group_admin(user: User = Depends(current_user)):
    if not group_admin(user.id):
        raise HTTPException(403, "Group administration denied")


def active_businesses():
    return (
        select(Business).join(Organization, Organization.id == Business.organization_id)
        .where(Organization.code == "grupo_kiki", Organization.is_active.is_(True),
               Business.is_active.is_(True))
    )


@router.get("/branches", dependencies=[Depends(require_group_admin)])
def list_branches(db: Session = Depends(get_db)):
    businesses = db.scalars(active_businesses().order_by(Business.name)).all()
    branches = db.scalars(active_branches().order_by(Branch.name, Branch.id)).all()
    return {
        "businesses": [{"id": item.id, "name": item.name} for item in businesses],
        "branches": [{"id": item.id, "name": item.name, "business_id": item.business_id}
                     for item in branches],
    }


class BranchCreate(BaseModel):
    business_id: UUID
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=125)]
    code: Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,50}$")]


@router.post("/branches", status_code=201,
             dependencies=[Depends(require_group_admin), Depends(require_admin_header)])
def create_branch(data: BranchCreate, db: Session = Depends(get_db)):
    with db.begin():
        business = db.scalar(active_businesses().where(Business.id == data.business_id))
        if business is None:
            raise HTTPException(404, "Business unavailable")
        branch_id = db.scalar(
            insert(Branch).values(business_id=business.id, organization_id=business.organization_id,
                                  code=data.code, name=data.name)
            .on_conflict_do_nothing(constraint="uq_branches_business_code")
            .returning(Branch.id)
        )
        if branch_id is None:
            raise HTTPException(409, "Branch code already exists")
        return {"id": branch_id, "name": data.name, "business_id": business.id}
