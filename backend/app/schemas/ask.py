"""Ask / explanation schemas."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class AskRequest(BaseModel):
    question: str
    member_id: UUID


class AskAdjustRequest(BaseModel):
    direction: Literal["simpler", "deeper"]
    interaction_id: UUID


class AskResponse(BaseModel):
    answer: str
    age_level: str
    topic_tags: list[str] = []
    follow_up_suggestions: list[str] = []
    interaction_id: UUID
