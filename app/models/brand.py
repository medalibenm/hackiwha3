from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import Enum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPkMixin
from app.models.enums import BrandStatusEnum

if TYPE_CHECKING:
    from app.models.brand_user import BrandUser
    from app.models.opportunity import Opportunity
    from app.models.platform_event import PlatformEvent


class Brand(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "brands"
    __table_args__ = (
        Index(
            "ix_brands_brand_identity_embedding",
            "brand_identity_embedding",
            postgresql_using="ivfflat",
            postgresql_with={"lists": 100},
            postgresql_ops={"brand_identity_embedding": "vector_cosine_ops"},
        ),
    )

    name: Mapped[str] = mapped_column(String, nullable=False)

    brand_identity: Mapped[str] = mapped_column(Text, nullable=False)
    brand_identity_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    brand_values: Mapped[str] = mapped_column(Text, nullable=False)
    brand_values_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    target_audience: Mapped[str] = mapped_column(Text, nullable=False)
    target_audience_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    industry: Mapped[str] = mapped_column(Text, nullable=False)
    industry_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    brand_voice: Mapped[str] = mapped_column(Text, nullable=False)
    brand_voice_embedding: Mapped[list[float] | None] = mapped_column(Vector(1024))

    status: Mapped[BrandStatusEnum] = mapped_column(
        Enum(BrandStatusEnum, native_enum=False, validate_strings=True),
        nullable=False,
        default=BrandStatusEnum.ACTIVE,
    )

    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="brand")
    brand_users: Mapped[list["BrandUser"]] = relationship(back_populates="brand")
    platform_events: Mapped[list["PlatformEvent"]] = relationship(back_populates="brand")

    def __repr__(self) -> str:
        return f"Brand(id={self.id!r}, name={self.name!r}, status={self.status!r})"
