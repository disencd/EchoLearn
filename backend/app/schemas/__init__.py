"""EchoLearn API schemas."""

from .ask import AskAdjustRequest, AskRequest, AskResponse
from .auth import LoginRequest, RegisterRequest, SwitchProfileRequest, TokenResponse
from .family import (
    FamilyContextCreate,
    FamilyContextResponse,
    FamilyCreate,
    FamilyMemberCreate,
    FamilyMemberResponse,
    FamilyMemberUpdate,
    FamilyPetCreate,
    FamilyPetResponse,
    FamilyResponse,
    FamilyUpdate,
)
from .quiz import (
    QuizAnswerRequest,
    QuizAnswerResponse,
    QuizQuestion,
    QuizResultResponse,
    QuizStartRequest,
    QuizStartResponse,
)
from .story import (
    StoryChoiceRequest,
    StoryGenerateRequest,
    StoryRateRequest,
    StoryResponse,
    StoryType,
)

__all__ = [
    "AskAdjustRequest",
    "AskRequest",
    "AskResponse",
    "LoginRequest",
    "RegisterRequest",
    "SwitchProfileRequest",
    "TokenResponse",
    "FamilyContextCreate",
    "FamilyContextResponse",
    "FamilyCreate",
    "FamilyMemberCreate",
    "FamilyMemberResponse",
    "FamilyMemberUpdate",
    "FamilyPetCreate",
    "FamilyPetResponse",
    "FamilyResponse",
    "FamilyUpdate",
    "QuizAnswerRequest",
    "QuizAnswerResponse",
    "QuizQuestion",
    "QuizResultResponse",
    "QuizStartRequest",
    "QuizStartResponse",
    "StoryChoiceRequest",
    "StoryGenerateRequest",
    "StoryRateRequest",
    "StoryResponse",
    "StoryType",
]
