from fastapi import APIRouter

from app.api.v1 import admin, auth, brands, opportunities

api_router = APIRouter()
api_router.include_router(brands.router)
api_router.include_router(auth.router)
api_router.include_router(opportunities.router)
api_router.include_router(admin.router)
