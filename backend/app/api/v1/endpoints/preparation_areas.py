from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.catalog_access import current_catalog_access
from app.database.connection import get_db
from app.database.models.preparation_area import PreparationArea
from app.schemas.preparation_area import PreparationAreaRead

router = APIRouter()


@router.get("", response_model=list[PreparationAreaRead])
def get_preparation_areas(access: dict = Depends(current_catalog_access), db: Session = Depends(get_db)):
    branch = access["branch"]
    statement = select(PreparationArea).where(
        PreparationArea.branch_id == branch.id,
        PreparationArea.organization_id == branch.organization_id,
        PreparationArea.is_active.is_(True),
    ).order_by(PreparationArea.name)
    return db.scalars(statement).all()
