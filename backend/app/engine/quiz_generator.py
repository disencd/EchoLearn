"""Quiz Engine -- Age-adapted quiz generation and grading."""

from __future__ import annotations

import json
import logging
import random
import uuid as _uuid
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.age_adapter import resolve_age_level
from app.models.family import FamilyMember
from app.models.quiz import QuizAttempt
from app.models.session import Interaction
from app.services.llm import LLMService

logger = logging.getLogger(__name__)

_ENCOURAGEMENT_CORRECT = [
    "Awesome job! You really know your stuff!",
    "That's exactly right! You're on fire!",
    "Perfect! Your brain is working great today!",
    "Nailed it! Keep up the amazing work!",
    "Yes! You've got a great memory!",
]

_ENCOURAGEMENT_INCORRECT = [
    "Good try! Here's a hint to help you out...",
    "Not quite, but you're thinking in the right direction!",
    "Almost! Let me explain so you'll remember next time...",
    "That's a tricky one! Here's what the answer is...",
    "Nice effort! Learning is all about trying!",
]


def _compute_age(dob: date) -> int:
    return (date.today() - dob).days // 365


class QuizEngine:
    def __init__(self, llm_service: LLMService) -> None:
        self._llm = llm_service

    async def generate_quiz(
        self,
        member_id: UUID,
        topic: str | None,
        num_questions: int,
        db: AsyncSession,
    ) -> dict:
        stmt = select(FamilyMember).where(FamilyMember.id == member_id)
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()
        if member is None:
            raise ValueError(f"FamilyMember with id={member_id} not found")

        age = _compute_age(member.date_of_birth)
        level = resolve_age_level(age)

        recent_stmt = (
            select(Interaction)
            .where(Interaction.member_id == member_id)
            .order_by(Interaction.timestamp.desc())
            .limit(10)
        )
        recent_result = await db.execute(recent_stmt)
        recent_interactions = recent_result.scalars().all()

        if topic:
            topic_context = f"Topic: {topic}"
        elif recent_interactions:
            recent_topics = []
            for inter in recent_interactions:
                if inter.topic_tags:
                    recent_topics.extend(inter.topic_tags)
                elif inter.input_text:
                    recent_topics.append(inter.input_text[:80])
            topic_context = (
                "Generate questions based on these recently discussed topics:\n"
                + "\n".join(f"- {t}" for t in recent_topics[:8])
            )
        else:
            topic_context = f"Topic: general knowledge appropriate for a {age}-year-old's interests"

        quiz_prompt = (
            f"Generate a quiz for {member.name} (age {age}).\n\n"
            f"{topic_context}\n\n"
            f"Number of questions: {num_questions}\n"
            f"Vocabulary level: grade {level.vocabulary_grade}\n"
            f"Question format: {level.question_format}\n\n"
            f"Return ONLY valid JSON in this exact format:\n"
            f'{{\n'
            f'  "questions": [\n'
            f'    {{\n'
            f'      "question_text": "the question",\n'
            f'      "question_type": "{level.question_format}",\n'
            f'      "options": ["A) ...", "B) ..."],\n'
            f'      "correct_answer": "the correct answer text",\n'
            f'      "explanation": "brief explanation"\n'
            f'    }}\n'
            f'  ]\n'
            f'}}\n\n'
            f"For short_answer and open_ended types, options should be null.\n"
            f"Make the quiz encouraging and fun!"
        )

        system_prompt = (
            f"You are EchoLearn's quiz generator for {member.name}, "
            f"age {age}. Generate age-appropriate, encouraging quiz questions. "
            f"Always respond with valid JSON only."
        )

        raw_response = await self._llm.generate(
            system_prompt=system_prompt,
            user_message=quiz_prompt,
            json_mode=True,
        )

        try:
            quiz_data = json.loads(raw_response)
            questions = quiz_data.get("questions", [])
        except (json.JSONDecodeError, KeyError):
            logger.error("Failed to parse quiz JSON for member=%s", member_id)
            questions = []

        quiz_id = str(_uuid.uuid4())
        for i, q in enumerate(questions):
            q["id"] = str(_uuid.uuid4())
            q["quiz_id"] = quiz_id
            q["sequence"] = i + 1

        return {"quiz_id": quiz_id, "questions": questions}

    async def grade_answer(
        self, quiz_attempt_id: UUID, answer: str, db: AsyncSession
    ) -> dict:
        stmt = select(QuizAttempt).where(QuizAttempt.id == quiz_attempt_id)
        result = await db.execute(stmt)
        attempt = result.scalar_one_or_none()
        if attempt is None:
            raise ValueError(f"QuizAttempt with id={quiz_attempt_id} not found")

        member_stmt = select(FamilyMember).where(FamilyMember.id == attempt.member_id)
        member_result = await db.execute(member_stmt)
        member = member_result.scalar_one_or_none()

        age = _compute_age(member.date_of_birth) if member else 10
        level = resolve_age_level(age)

        grading_prompt = (
            f"Grade this quiz answer for {member.name if member else 'a student'} (age {age}).\n\n"
            f"Question: {attempt.question_text}\n"
            f"Correct answer: {attempt.correct_answer}\n"
            f"Student's answer: {answer}\n"
            f"Question type: {attempt.question_type}\n\n"
            f'Return ONLY valid JSON: {{"is_correct": true/false, "explanation": "brief explanation"}}'
        )

        raw_response = await self._llm.generate(
            system_prompt="You are a kind quiz grader. Be generous with partial credit. Respond with JSON only.",
            user_message=grading_prompt,
            json_mode=True,
        )

        try:
            grade_data = json.loads(raw_response)
            is_correct = grade_data.get("is_correct", False)
            explanation = grade_data.get("explanation", "")
        except (json.JSONDecodeError, KeyError):
            is_correct = answer.strip().lower() == attempt.correct_answer.strip().lower()
            explanation = f"The correct answer is: {attempt.correct_answer}"

        encouragement = random.choice(
            _ENCOURAGEMENT_CORRECT if is_correct else _ENCOURAGEMENT_INCORRECT
        )

        attempt.user_answer = answer
        attempt.is_correct = is_correct
        await db.flush()

        return {
            "is_correct": is_correct,
            "explanation": explanation,
            "encouragement": encouragement,
            "correct_answer": attempt.correct_answer,
        }
