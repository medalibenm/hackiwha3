from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.stats import Stats
from app.services import stats_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=Stats)
async def get_stats(db: AsyncSession = Depends(get_db)) -> Stats:
    return await stats_service.compute_platform_stats(db)


@router.get("/cost-report")
async def get_cost_report(
    window_days: int = Query(7, ge=1), db: AsyncSession = Depends(get_db)
) -> dict:
    window = timedelta(days=window_days)
    return {
        "window_days": window_days,
        "by_provider": await stats_service.compute_cost_report(db, window),
        "fallback_rate_percent": await stats_service.compute_fallback_rate(db, window),
    }
