import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin
from app.models.enums import RiskLevelEnum

if TYPE_CHECKING:
    from app.models.opportunity import Opportunity


class RiskAssessment(UUIDPkMixin, Base):
    __tablename__ = "risk_assessments"

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("opportunities.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    risk_level: Mapped[RiskLevelEnum] = mapped_column(
        Enum(RiskLevelEnum, native_enum=False, validate_strings=True), nullable=False
    )
    risk_factors: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    opportunity: Mapped["Opportunity"] = relationship(back_populates="risk_assessment")

    def __repr__(self) -> str:
        return f"RiskAssessment(id={self.id!r}, opportunity_id={self.opportunity_id!r}, risk_level={self.risk_level!r})"
