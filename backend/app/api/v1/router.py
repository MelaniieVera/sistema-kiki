from fastapi import APIRouter
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.categories import router as categories_router
from app.api.v1.endpoints.preparation_areas import (
    router as preparation_areas_router
)
from app.api.v1.endpoints.group import router as group_router
from app.api.v1.endpoints.products import router as products_router


api_router = APIRouter()

api_router.include_router(
    categories_router,
    prefix="/categories",
    tags = ["Categories"],
)

api_router.include_router(
    preparation_areas_router,
    prefix="/preparation-areas",
    tags= ["Preparation Areas"],
)

api_router.include_router(
    products_router,
    prefix="/products",
    tags=["Products"],
)

api_router.include_router(auth_router, prefix="/auth", tags=["Admin session"])

api_router.include_router(group_router, prefix="/group", tags=["Group administration"])
