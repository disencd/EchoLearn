"""EchoLearn database models.

Import all models here so that Alembic and other tools can discover them.
"""

from app.models.base import Base, BaseModel, TimestampMixin
from app.models.content import CuratedStoryTemplate, StorySession, TopicKnowledgeBase
from app.models.family import (
    Family,
    FamilyContext,
    FamilyMember,
    FamilyPet,
    MemberRole,
    SubscriptionTier,
)
from app.models.quiz import QuestionType, QuizAttempt
from app.models.session import (
    FeedbackType,
    InputType,
    Interaction,
    Session,
    SessionMode,
)

__all__ = [
    "Base",
    "BaseModel",
    "TimestampMixin",
    "Family",
    "FamilyMember",
    "FamilyPet",
    "FamilyContext",
    "SubscriptionTier",
    "MemberRole",
    "Session",
    "Interaction",
    "SessionMode",
    "InputType",
    "FeedbackType",
    "QuizAttempt",
    "QuestionType",
    "StorySession",
    "TopicKnowledgeBase",
    "CuratedStoryTemplate",
]
