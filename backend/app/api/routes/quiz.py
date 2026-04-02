"""Quiz API routes."""

import json
import uuid as uuid_mod
from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_llm_service
from app.db import get_db
from app.engine.age_adapter import resolve_age_level
from app.models.family import FamilyMember
from app.models.quiz import QuizAttempt
from app.models.session import Interaction, Session
from app.schemas.quiz import (
    QuizAnswerRequest,
    QuizAnswerResponse,
    QuizQuestion,
    QuizStartRequest,
    QuizStartResponse,
    QuizResultResponse,
)
from app.services.llm import LLMService

router = APIRouter(prefix="/quiz", tags=["quiz"])

QUIZ_SYSTEM_PROMPT = """You are EchoLearn's quiz generator. Create age-appropriate quiz questions.

Rules:
- Vocabulary: grade {vocab_grade} level
- Question format: {question_format}
- Tone: encouraging, fun, never punitive
- For young children: use silly wrong answers to make it fun
- Always include a brief explanation with each correct answer

Return a JSON object with a "questions" array. Each question has:
- "question_text": the question
- "question_type": "{question_format}"
- "options": array of options (for multiple_choice/binary), null for open_ended
- "correct_answer": the correct answer
- "explanation": brief explanation of the answer
"""

QUIZ_USER_PROMPT = """Generate {num} quiz questions for {name} (age {age}) about: {topic}

Recent things they've learned about:
{recent_topics}

Make the questions fun and educational!"""


@router.post("/start", response_model=QuizStartResponse)
async def start_quiz(
    body: QuizStartRequest,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm: LLMService = Depends(get_llm_service),
):
    """Start a new quiz session."""
    # Look up member
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == body.member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    age = (date.today() - member.date_of_birth).days // 365
    level = resolve_age_level(age)

    # Get recent interaction topics for context
    recent_result = await db.execute(
        select(Interaction)
        .where(Interaction.member_id == member.id)
        .order_by(Interaction.timestamp.desc())
        .limit(10)
    )
    recent_interactions = recent_result.scalars().all()
    recent_topics = set()
    for inter in recent_interactions:
        if inter.topic_tags:
            recent_topics.update(inter.topic_tags)

    topic = body.topic or (", ".join(recent_topics) if recent_topics else "general knowledge")

    system_prompt = QUIZ_SYSTEM_PROMPT.format(
        vocab_grade=level.vocabulary_grade,
        question_format=level.question_format,
    )
    user_prompt = QUIZ_USER_PROMPT.format(
        num=body.num_questions,
        name=member.name,
        age=age,
        topic=topic,
        recent_topics=", ".join(recent_topics) if recent_topics else "various topics",
    )

    response_text = await llm.generate(
        system_prompt=system_prompt,
        user_message=user_prompt,
        temperature=0.7,
        json_mode=True,
    )

    try:
        data = json.loads(response_text)
        questions_data = data.get("questions", [])
    except json.JSONDecodeError:
        questions_data = []

    # Create quiz session
    session = Session(member_id=member.id, mode="quiz")
    db.add(session)
    await db.flush()

    # Create quiz attempts (one per question)
    questions = []
    for q in questions_data:
        attempt = QuizAttempt(
            session_id=session.id,
            member_id=member.id,
            topic=topic,
            question_text=q.get("question_text", ""),
            question_type=q.get("question_type", level.question_format),
            options=q.get("options"),
            correct_answer=q.get("correct_answer", ""),
            user_answer="",
            is_correct=False,
            difficulty_level=level.level_key,
            answered_at=datetime.utcnow(),
            time_taken_ms=0,
        )
        db.add(attempt)
        await db.flush()

        questions.append(QuizQuestion(
            id=attempt.id,
            question_text=attempt.question_text,
            question_type=attempt.question_type,
            options=attempt.options,
        ))

    return QuizStartResponse(quiz_id=session.id, questions=questions)


@router.post("/{quiz_id}/answer", response_model=QuizAnswerResponse)
async def answer_question(
    quiz_id: UUID,
    body: QuizAnswerRequest,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm: LLMService = Depends(get_llm_service),
):
    """Submit an answer to a quiz question."""
    result = await db.execute(
        select(QuizAttempt).where(QuizAttempt.id == body.question_id)
    )
    attempt = result.scalar_one_or_none()
    if not attempt:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check answer
    is_correct = body.answer.strip().lower() == attempt.correct_answer.strip().lower()
    attempt.user_answer = body.answer
    attempt.is_correct = is_correct
    attempt.answered_at = datetime.utcnow()

    # Generate encouragement
    if is_correct:
        encouragement = "Amazing job! You got it right!"
    else:
        encouragement = f"Good try! The answer is: {attempt.correct_answer}. Keep going!"

    # Generate explanation using LLM
    explanation = await llm.generate(
        system_prompt="Give a brief, encouraging 1-2 sentence explanation of this answer to a child.",
        user_message=f"Question: {attempt.question_text}\nCorrect answer: {attempt.correct_answer}",
        temperature=0.5,
        max_tokens=150,
    )

    return QuizAnswerResponse(
        is_correct=is_correct,
        explanation=explanation,
        encouragement=encouragement,
        correct_answer=attempt.correct_answer,
    )


@router.get("/{quiz_id}/results", response_model=QuizResultResponse)
async def get_quiz_results(
    quiz_id: UUID,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get quiz results summary."""
    result = await db.execute(
        select(QuizAttempt).where(QuizAttempt.session_id == quiz_id)
    )
    attempts = result.scalars().all()
    if not attempts:
        raise HTTPException(status_code=404, detail="Quiz not found")

    total = len(attempts)
    correct = sum(1 for a in attempts if a.is_correct)
    topic = attempts[0].topic

    results = [
        {
            "question": a.question_text,
            "user_answer": a.user_answer,
            "correct_answer": a.correct_answer,
            "is_correct": a.is_correct,
        }
        for a in attempts
    ]

    return QuizResultResponse(
        quiz_id=quiz_id,
        total_questions=total,
        correct_answers=correct,
        score_percent=(correct / total * 100) if total > 0 else 0,
        topic=topic,
        results=results,
    )
