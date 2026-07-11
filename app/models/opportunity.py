import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin
from app.models.enums import OpportunityStatusEnum

if TYPE_CHECKING:
    from app.models.brand import Brand
    from app.models.campaign_recommendation import CampaignRecommendation
    from app.models.event import Event
    from app.models.platform_event import PlatformEvent
    from app.models.risk_assessment import RiskAssessment


class Opportunity(UUIDPkMixin, Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        UniqueConstraint("event_id", "brand_id"),
        Index("ix_opportunities_brand_id_status", "brand_id", "status"),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("brands.id", ondelete="CASCADE"), nullable=False
    )

    similarity_theme: Mapped[float] = mapped_column(Float, nullable=False)
    similarity_ethical: Mapped[float] = mapped_column(Float, nullable=False)
    similarity_audience: Mapped[float] = mapped_column(Float, nullable=False)
    similarity_industry: Mapped[float] = mapped_column(Float, nullable=False)
    similarity_voice: Mapped[float] = mapped_column(Float, nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)

    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_reasoning: Mapped[dict] = mapped_column(JSONB, nullable=False)

    status: Mapped[OpportunityStatusEnum] = mapped_column(
        Enum(OpportunityStatusEnum, native_enum=False, validate_strings=True),
        nullable=False,
        default=OpportunityStatusEnum.PENDING,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    event: Mapped["Event"] = relationship(back_populates="opportunities")
    brand: Mapped["Brand"] = relationship(back_populates="opportunities")
    risk_assessment: Mapped["RiskAssessment | None"] = relationship(back_populates="opportunity")
    campaign_recommendation: Mapped["CampaignRecommendation | None"] = relationship(
        back_populates="opportunity"
    )
    platform_events: Mapped[list["PlatformEvent"]] = relationship(back_populates="opportunity")

    def __repr__(self) -> str:
        return f"Opportunity(id={self.id!r}, event_id={self.event_id!r}, brand_id={self.brand_id!r})"
