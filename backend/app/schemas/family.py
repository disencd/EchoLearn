"""Family and family-member schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, computed_field


# ── Create / Update ──────────────────────────────────────────────────────────


class FamilyCreate(BaseModel):
    name: str


class FamilyUpdate(BaseModel):
    name: Optional[str] = None
    settings: Optional[dict] = None


class FamilyMemberCreate(BaseModel):
    name: str
    role: str
    date_of_birth: date
    interests: list[str] = []
    email: Optional[str] = None
    password: Optional[str] = None


class FamilyMemberUpdate(BaseModel):
    name: Optional[str] = None
    date_of_birth: Optional[date] = None
    interests: Optional[list[str]] = None
    voice_preference: Optional[str] = None
    reading_level: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: Optional[bool] = None


class FamilyPetCreate(BaseModel):
    name: str
    type: str


class FamilyContextCreate(BaseModel):
    fact: str


# ── Response ─────────────────────────────────────────────────────────────────


class FamilyMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    family_id: UUID
    name: str
    role: str
    date_of_birth: date
    avatar_url: Optional[str] = None
    voice_preference: Optional[str] = None
    interests: list[str] = []
    reading_level: Optional[str] = None
    is_active: bool = True
    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def age(self) -> int:
        today = date.today()
        born = self.date_of_birth
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


class FamilyPetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    family_id: UUID
    name: str
    type: str


class FamilyContextResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    family_id: UUID
    fact: str
    added_by: Optional[UUID] = None
    created_at: datetime


class FamilyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    subscription_tier: str = "free"
    settings: dict = {}
    members: list[FamilyMemberResponse] = []
    pets: list[FamilyPetResponse] = []
    created_at: datetime
