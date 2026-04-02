"""Quiz schemas."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class QuizStartRequest(BaseModel):
    member_id: UUID
    topic: Optional[str] = None
    num_questions: int = 5


class QuizAnswerRequest(BaseModel):
    question_id: UUID
    answer: str


class QuizAnswerResponse(BaseModel):
    is_correct: bool
    explanation: str
    encouragement: str
    correct_answer: str


class QuizQuestion(BaseModel):
    id: UUID
    question_text: str
    question_type: str
    options: Optional[list[str]] = None


class QuizStartResponse(BaseModel):
    quiz_id: UUID
    questions: list[QuizQuestion] = []


class QuizResultResponse(BaseModel):
    quiz_id: UUID
    total_questions: int
    correct_answers: int
    score_percent: float
    topic: str
    results: list[dict] = []
