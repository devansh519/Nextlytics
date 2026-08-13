from fastapi import APIRouter

from .routes import health, datasets, analysis


api_router = APIRouter()

api_router.include_router(
    health.router,
)

api_router.include_router(
    datasets.router,
)
api_router.include_router(
    analysis.router
)