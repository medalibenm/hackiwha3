from datetime import datetime
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Enum, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin
from app.models.enums import EventStatusEnum, SentimentEnum, TrendStageEnum

if TYPE_CHECKING:
    from app.models.opportunity import Opportunity
    from app.models.trend_signal import TrendSignal


class Event(UUIDPkMixin, Base):
    __tablename__ = "events"
    __table_args__ = (
        Index(
            "ix_events_theme_embedding",
            "theme_embedding",
            postgresql_using="ivfflat",
            postgresql_with={"lists": 100},
            postgresql_ops={"theme_embedding": "vector_cosine_ops"},
        ),
        Index("ix_events_status_verified_at", "status", "verified_at"),
    )

    title: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    sentiment: Mapped[SentimentEnum | None] = mapped_column(
        Enum(SentimentEnum, native_enum=False, validate_strings=True)
    )
    trend_stage: Mapped[TrendStageEnum | None] = mapped_column(
        Enum(TrendStageEnum, native_enum=False, validate_strings=True)
    )

    theme: Mapped[str] = mapped_column(Text, nullable=False)
    theme_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    ethical_alignment: Mapped[str] = mapped_column(Text, nullable=False)
    ethical_alignment_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    target_audience: Mapped[str] = mapped_column(Text, nullable=False)
    target_audience_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    industry: Mapped[str] = mapped_column(Text, nullable=False)
    industry_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    brand_voice: Mapped[str] = mapped_column(Text, nullable=False)
    brand_voice_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    status: Mapped[EventStatusEnum] = mapped_column(
        Enum(EventStatusEnum, native_enum=False, validate_strings=True),
        nullable=False,
        default=EventStatusEnum.RAW,
    )
    source_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    trend_signals: Mapped[list["TrendSignal"]] = relationship(back_populates="event")
    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="event")

    def __repr__(self) -> str:
        return f"Event(id={self.id!r}, title={self.title!r}, status={self.status!r})"
