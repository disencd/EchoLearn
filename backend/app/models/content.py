"""Content models: StorySession, TopicKnowledgeBase, CuratedStoryTemplate."""

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class StorySession(BaseModel):
    __tablename__ = "story_sessions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    personalization_context: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=None
    )
    age_level: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)

    session: Mapped["Session"] = relationship("Session", back_populates="story_sessions")
    member: Mapped["FamilyMember"] = relationship("FamilyMember")


class TopicKnowledgeBase(BaseModel):
    __tablename__ = "topic_knowledge_base"

    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(255), nullable=False)
    facts: Mapped[dict] = mapped_column(JSONB, nullable=False)
    embedding = mapped_column(Vector(1536), nullable=True)
    difficulty_spectrum: Mapped[dict | None] = mapped_column(JSONB, nullable=True, default=None)


class CuratedStoryTemplate(BaseModel):
    __tablename__ = "curated_story_templates"

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    age_level: Mapped[str] = mapped_column(String(50), nullable=False)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    moral: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    category: Mapped[str] = mapped_column(String(255), nullable=False)


from app.models.family import FamilyMember  # noqa: E402, F401
from app.models.session import Session  # noqa: E402, F401
