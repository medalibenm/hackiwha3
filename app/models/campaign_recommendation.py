import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin

if TYPE_CHECKING:
    from app.models.opportunity import Opportunity


class CampaignRecommendation(UUIDPkMixin, Base):
    __tablename__ = "campaign_recommendations"

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("opportunities.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    concepts: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    content_ideas: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    ad_angles: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    cta: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    opportunity: Mapped["Opportunity"] = relationship(back_populates="campaign_recommendation")

    def __repr__(self) -> str:
        return f"CampaignRecommendation(id={self.id!r}, opportunity_id={self.opportunity_id!r})"
