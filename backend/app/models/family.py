"""Family-related models: Family, FamilyMember, FamilyPet, FamilyContext."""

import enum
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class SubscriptionTier(str, enum.Enum):
    FREE = "free"
    PLUS = "plus"
    PREMIUM = "premium"


class MemberRole(str, enum.Enum):
    PARENT = "parent"
    CHILD = "child"


class Family(BaseModel):
    __tablename__ = "families"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    subscription_tier: Mapped[SubscriptionTier] = mapped_column(
        String(50), nullable=False, default=SubscriptionTier.FREE, server_default="free"
    )
    settings: Mapped[dict | None] = mapped_column(JSONB, nullable=True, default=None)

    members: Mapped[list["FamilyMember"]] = relationship(
        back_populates="family", cascade="all, delete-orphan"
    )
    pets: Mapped[list["FamilyPet"]] = relationship(
        back_populates="family", cascade="all, delete-orphan"
    )
    contexts: Mapped[list["FamilyContext"]] = relationship(
        back_populates="family", cascade="all, delete-orphan"
    )


class FamilyMember(BaseModel):
    __tablename__ = "family_members"

    family_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("families.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[MemberRole] = mapped_column(String(50), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True, default=None)
    voice_preference: Mapped[str | None] = mapped_column(String(100), nullable=True, default=None)
    interests: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True, default=None)
    reading_level: Mapped[str | None] = mapped_column(String(50), nullable=True, default=None)
    pin_hash: Mapped[str | None] = mapped_column(String(255), nullable=True, default=None)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    email: Mapped[str | None] = mapped_column(String(320), nullable=True, default=None, unique=True)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True, default=None)

    family: Mapped["Family"] = relationship(back_populates="members")
    sessions: Mapped[list["Session"]] = relationship(
        "Session", back_populates="member", cascade="all, delete-orphan"
    )
    interactions: Mapped[list["Interaction"]] = relationship(
        "Interaction", back_populates="member", cascade="all, delete-orphan"
    )
    added_contexts: Mapped[list["FamilyContext"]] = relationship(
        back_populates="added_by_member", cascade="all, delete-orphan"
    )


class FamilyPet(BaseModel):
    __tablename__ = "family_pets"

    family_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("families.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(100), nullable=False)

    family: Mapped["Family"] = relationship(back_populates="pets")


class FamilyContext(BaseModel):
    __tablename__ = "family_contexts"

    family_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("families.id", ondelete="CASCADE"), nullable=False
    )
    fact: Mapped[str] = mapped_column(Text, nullable=False)
    embedding = mapped_column(Vector(1536), nullable=True)
    added_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id", ondelete="SET NULL"), nullable=True
    )

    family: Mapped["Family"] = relationship(back_populates="contexts")
    added_by_member: Mapped["FamilyMember | None"] = relationship(back_populates="added_contexts")


# Lazy imports for type resolution - these are string-referenced in relationships
# and resolved when __init__.py imports all modules together
from app.models.session import Interaction, Session  # noqa: E402, F401
