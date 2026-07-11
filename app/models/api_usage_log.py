from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, UUIDPkMixin
from app.models.enums import APIProviderEnum


class APIUsageLog(UUIDPkMixin, Base):
    __tablename__ = "api_usage_log"

    provider: Mapped[APIProviderEnum] = mapped_column(
        Enum(APIProviderEnum, native_enum=False, validate_strings=True), nullable=False
    )
    endpoint: Mapped[str | None] = mapped_column(String)
    calls: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    tokens_in: Mapped[int | None] = mapped_column(Integer)
    tokens_out: Mapped[int | None] = mapped_column(Integer)
    cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))

    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"APIUsageLog(id={self.id!r}, provider={self.provider!r}, calls={self.calls!r})"
