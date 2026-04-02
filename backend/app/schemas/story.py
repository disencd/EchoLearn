"""Story schemas."""

from __future__ import annotations

from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

StoryType = Literal["concept", "bedtime", "adventure", "history", "moral"]


class StoryGenerateRequest(BaseModel):
    member_id: UUID
    topic: Optional[str] = None
    type: StoryType = "concept"


class StoryChoiceRequest(BaseModel):
    choice_point_id: str
    selected: str


class StoryRateRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)


class StoryResponse(BaseModel):
    story_id: UUID
    title: str
    text: str
    choice_points: list[dict] = []
    age_level: str
    topic: str
