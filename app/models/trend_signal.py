import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin

if TYPE_CHECKING:
    from app.models.event import Event


class TrendSignal(UUIDPkMixin, Base):
    __tablename__ = "trend_signals"
    __table_args__ = (
        UniqueConstraint("source", "external_id"),
        Index("ix_trend_signals_event_id", "event_id"),
    )

    source: Mapped[str] = mapped_column(String, nullable=False, default="currentsapi")
    external_id: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    url: Mapped[str] = mapped_column(String, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)

    event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="SET NULL")
    )

    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    event: Mapped["Event | None"] = relationship(back_populates="trend_signals")

    def __repr__(self) -> str:
        return f"TrendSignal(id={self.id!r}, source={self.source!r}, external_id={self.external_id!r})"
