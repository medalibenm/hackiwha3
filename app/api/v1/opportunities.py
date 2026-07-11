import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_brand_user
from app.database.session import get_db
from app.models.brand_user import BrandUser
from app.models.enums import OpportunityStatusEnum
from app.schemas.common import MessageResponse
from app.schemas.opportunity import (
    OpportunityDetailOut,
    OpportunityListOut,
    OpportunityStatusUpdateRequest,
)
from app.schemas.platform_event import FeedbackRequest
from app.services import feedback_service, opportunity_service

router = APIRouter(prefix="/opportunities", tags=["opportunities"])


@router.get("", response_model=OpportunityListOut)
async def list_opportunities(
    status: OpportunityStatusEnum | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> OpportunityListOut:
    items, total = await opportunity_service.list_opportunities(
        db, current_user.brand_id, status, skip, limit
    )
    return OpportunityListOut(items=items, total=total, skip=skip, limit=limit)


@router.get("/{opportunity_id}", response_model=OpportunityDetailOut)
async def get_opportunity(
    opportunity_id: uuid.UUID,
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> OpportunityDetailOut:
    return await opportunity_service.get_opportunity_detail(
        db, opportunity_id, current_user.brand_id
    )


@router.patch("/{opportunity_id}/status", response_model=OpportunityDetailOut)
async def update_status(
    opportunity_id: uuid.UUID,
    data: OpportunityStatusUpdateRequest,
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> OpportunityDetailOut:
    return await opportunity_service.update_status(
        db, opportunity_id, current_user.brand_id, data.status
    )


@router.post("/{opportunity_id}/seen", response_model=MessageResponse)
async def mark_seen(
    opportunity_id: uuid.UUID,
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await feedback_service.mark_seen(db, opportunity_id, current_user.brand_id)
    return MessageResponse(message="Marked as seen")


@router.post("/{opportunity_id}/feedback", response_model=MessageResponse)
async def submit_feedback(
    opportunity_id: uuid.UUID,
    data: FeedbackRequest,
    current_user: BrandUser = Depends(get_current_brand_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await feedback_service.submit_feedback(
        db, opportunity_id, current_user.brand_id, data.feedback
    )
    return MessageResponse(message="Feedback recorded")
