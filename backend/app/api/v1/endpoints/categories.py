from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.catalog_access import current_catalog_access
from app.database.connection import get_db
from app.database.models.category import Category
from app.schemas.category import CategoryRead

router = APIRouter()


@router.get("", response_model=list[CategoryRead])
def get_categories(access: dict = Depends(current_catalog_access), db: Session = Depends(get_db)):
    branch = access["branch"]
    statement = select(Category).where(
        Category.business_id == branch.business_id,
        Category.organization_id == branch.organization_id,
        Category.is_active.is_(True),
    ).order_by(Category.display_order)
    return db.scalars(statement).all()
