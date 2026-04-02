"""Progress (Parent Dashboard) API routes."""

from datetime import date, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import Integer, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db import get_db
from app.models.family import Family, FamilyMember
from app.models.quiz import QuizAttempt
from app.models.session import Interaction, Session
from app.models.content import StorySession

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/{member_id}")
async def get_member_progress(
    member_id: UUID,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get overall learning stats for a member."""
    # Verify member belongs to family
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Total sessions
    session_count = await db.execute(
        select(func.count()).select_from(Session).where(Session.member_id == member_id)
    )
    total_sessions = session_count.scalar() or 0

    # Total interactions
    interaction_count = await db.execute(
        select(func.count()).select_from(Interaction).where(Interaction.member_id == member_id)
    )
    total_interactions = interaction_count.scalar() or 0

    # Quiz stats
    quiz_result = await db.execute(
        select(
            func.count().label("total"),
            func.sum(func.cast(QuizAttempt.is_correct, Integer)).label("correct"),
        )
        .select_from(QuizAttempt)
        .where(QuizAttempt.member_id == member_id)
    )
    quiz_row = quiz_result.one()
    total_quiz = quiz_row.total or 0
    correct_quiz = quiz_row.correct or 0

    # Stories completed
    story_count = await db.execute(
        select(func.count())
        .select_from(StorySession)
        .where(StorySession.member_id == member_id, StorySession.completed == True)
    )
    completed_stories = story_count.scalar() or 0

    age = (date.today() - member.date_of_birth).days // 365

    return {
        "member_id": str(member_id),
        "name": member.name,
        "age": age,
        "total_sessions": total_sessions,
        "total_questions_asked": total_interactions,
        "quiz_attempts": total_quiz,
        "quiz_correct": correct_quiz,
        "quiz_accuracy": (correct_quiz / total_quiz * 100) if total_quiz > 0 else 0,
        "stories_completed": completed_stories,
    }


@router.get("/{member_id}/topics")
async def get_topic_mastery(
    member_id: UUID,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get topic mastery breakdown for a member."""
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Member not found")

    # Get quiz attempts grouped by topic
    quiz_result = await db.execute(
        select(
            QuizAttempt.topic,
            func.count().label("total"),
            func.sum(func.cast(QuizAttempt.is_correct, Integer)).label("correct"),
        )
        .where(QuizAttempt.member_id == member_id)
        .group_by(QuizAttempt.topic)
    )

    topics = []
    for row in quiz_result.all():
        accuracy = (row.correct / row.total * 100) if row.total > 0 else 0
        if accuracy >= 90:
            mastery = "mastered"
        elif accuracy >= 70:
            mastery = "confident"
        elif accuracy >= 50:
            mastery = "practicing"
        else:
            mastery = "learning"

        topics.append({
            "topic": row.topic,
            "total_attempts": row.total,
            "correct": row.correct or 0,
            "accuracy": accuracy,
            "mastery_level": mastery,
        })

    return {"member_id": str(member_id), "topics": topics}


@router.get("/{member_id}/history")
async def get_session_history(
    member_id: UUID,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 20,
):
    """Get recent session history for a member."""
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Member not found")

    sessions_result = await db.execute(
        select(Session)
        .where(Session.member_id == member_id)
        .order_by(Session.started_at.desc())
        .limit(limit)
    )
    sessions = sessions_result.scalars().all()

    history = []
    for session in sessions:
        interactions_result = await db.execute(
            select(Interaction)
            .where(Interaction.session_id == session.id)
            .order_by(Interaction.timestamp)
        )
        interactions = interactions_result.scalars().all()

        history.append({
            "session_id": str(session.id),
            "mode": session.mode,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "interactions": [
                {
                    "question": i.input_text,
                    "answer": i.response_text[:200] + "..." if len(i.response_text) > 200 else i.response_text,
                    "age_level": i.age_level_used,
                    "topics": i.topic_tags,
                }
                for i in interactions
            ],
        })

    return {"member_id": str(member_id), "history": history}


@router.get("/family")
async def get_family_overview(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get family-wide learning overview."""
    members_result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.family_id == user["family_id"],
            FamilyMember.is_active == True,
        )
    )
    members = members_result.scalars().all()

    # Last 7 days
    week_ago = datetime.utcnow() - timedelta(days=7)

    overview = []
    for member in members:
        # Recent interactions count
        count_result = await db.execute(
            select(func.count())
            .select_from(Interaction)
            .where(
                Interaction.member_id == member.id,
                Interaction.timestamp >= week_ago,
            )
        )
        recent_count = count_result.scalar() or 0

        # Recent topics
        topics_result = await db.execute(
            select(Interaction.topic_tags)
            .where(
                Interaction.member_id == member.id,
                Interaction.timestamp >= week_ago,
            )
            .limit(20)
        )
        all_tags = set()
        for row in topics_result.all():
            if row[0]:
                all_tags.update(row[0])

        age = (date.today() - member.date_of_birth).days // 365

        overview.append({
            "member_id": str(member.id),
            "name": member.name,
            "role": member.role,
            "age": age,
            "questions_this_week": recent_count,
            "topics_explored": list(all_tags)[:10],
        })

    return {"family_id": str(user["family_id"]), "members": overview}
