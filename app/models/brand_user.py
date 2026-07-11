import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPkMixin
from app.models.enums import BrandUserRoleEnum

if TYPE_CHECKING:
    from app.models.brand import Brand


class BrandUser(UUIDPkMixin, Base):
    __tablename__ = "brand_users"

    brand_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("brands.id", ondelete="CASCADE"), nullable=False
    )
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[BrandUserRoleEnum] = mapped_column(
        Enum(BrandUserRoleEnum, native_enum=False, validate_strings=True),
        nullable=False,
        default=BrandUserRoleEnum.MEMBER,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    brand: Mapped["Brand"] = relationship(back_populates="brand_users")

    def __repr__(self) -> str:
        return f"BrandUser(id={self.id!r}, email={self.email!r}, role={self.role!r})"
