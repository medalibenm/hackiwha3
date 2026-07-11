import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin

if TYPE_CHECKING:
    from app.models.brand import Brand
    from app.models.opportunity import Opportunity


class PlatformEvent(UUIDPkMixin, Base):
    __tablename__ = "platform_events"

    opportunity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False
    )
    brand_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("brands.id", ondelete="CASCADE"), nullable=False
    )

    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    feedback: Mapped[str | None] = mapped_column(String)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    opportunity: Mapped["Opportunity"] = relationship(back_populates="platform_events")
    brand: Mapped["Brand"] = relationship(back_populates="platform_events")

    def __repr__(self) -> str:
        return f"PlatformEvent(id={self.id!r}, opportunity_id={self.opportunity_id!r}, brand_id={self.brand_id!r})"
