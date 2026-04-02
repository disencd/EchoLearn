"""Session and Interaction models for tracking user conversations."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import BaseModel


class SessionMode(str, enum.Enum):
    ASK = "ask"
    STORY = "story"
    QUIZ = "quiz"
    FREEFORM = "freeform"


class InputType(str, enum.Enum):
    VOICE = "voice"
    TEXT = "text"


class FeedbackType(str, enum.Enum):
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"


class Session(BaseModel):
    __tablename__ = "sessions"

    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id", ondelete="CASCADE"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    mode: Mapped[SessionMode] = mapped_column(String(50), nullable=False)
    device_info: Mapped[dict | None] = mapped_column(JSONB, nullable=True, default=None)

    member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="sessions")
    interactions: Mapped[list["Interaction"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    quiz_attempts: Mapped[list["QuizAttempt"]] = relationship(
        "QuizAttempt", back_populates="session", cascade="all, delete-orphan"
    )
    story_sessions: Mapped[list["StorySession"]] = relationship(
        "StorySession", back_populates="session", cascade="all, delete-orphan"
    )


class Interaction(BaseModel):
    __tablename__ = "interactions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id", ondelete="CASCADE"), nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    input_type: Mapped[InputType] = mapped_column(String(50), nullable=False)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    input_audio_url: Mapped[str | None] = mapped_column(String(512), nullable=True, default=None)
    response_text: Mapped[str] = mapped_column(Text, nullable=False)
    response_audio_url: Mapped[str | None] = mapped_column(String(512), nullable=True, default=None)
    age_level_used: Mapped[str] = mapped_column(String(50), nullable=False)
    topic_tags: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True, default=None)
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    feedback: Mapped[str | None] = mapped_column(String(50), nullable=True, default=None)

    session: Mapped["Session"] = relationship(back_populates="interactions")
    member: Mapped["FamilyMember"] = relationship("FamilyMember", back_populates="interactions")


from app.models.content import StorySession  # noqa: E402, F401
from app.models.family import FamilyMember  # noqa: E402, F401
from app.models.quiz import QuizAttempt  # noqa: E402, F401
