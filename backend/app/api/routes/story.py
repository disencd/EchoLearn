"""Story API routes."""

import re
import uuid as uuid_mod
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_llm_service
from app.db import get_db
from app.engine.age_adapter import resolve_age_level
from app.models.content import StorySession
from app.models.family import FamilyMember, FamilyPet
from app.models.session import Session
from app.schemas.story import (
    StoryChoiceRequest,
    StoryGenerateRequest,
    StoryRateRequest,
    StoryResponse,
)
from app.services.llm import LLMService

router = APIRouter(prefix="/story", tags=["story"])

STORY_SYSTEM_PROMPT = """You are EchoLearn's storyteller. You create engaging, educational stories \
personalized for children.

Rules:
- Use vocabulary appropriate for grade {vocab_grade} level
- Keep sentences under {max_words} words
- Include the child's name and details naturally
- Mark choice points as [CHOICE: option_a | option_b]
- Mark knowledge checks as [CHECK: question]
- End with a gentle summary of what was learned
- Tone: warm, encouraging, wonder-filled
- NEVER include scary, violent, or inappropriate content
"""

STORY_USER_PROMPT = """Write a {story_type} story for {name} (age {age}).

Topic to teach: {topic}

Personalization:
- Main character name: {name}
{pet_line}
- Interests: {interests}
{family_fact_line}

Constraints:
- Length: approximately {word_count} words
- Include 1-2 choice points marked as [CHOICE: option_a | option_b]
- Include 1 knowledge check marked as [CHECK: question]
"""


def _parse_choice_points(text: str) -> list[dict]:
    """Extract [CHOICE: a | b] markers from story text."""
    choices = []
    for match in re.finditer(r"\[CHOICE:\s*(.+?)\s*\|\s*(.+?)\s*\]", text):
        choices.append({
            "id": str(uuid_mod.uuid4()),
            "option_a": match.group(1).strip(),
            "option_b": match.group(2).strip(),
            "position": match.start(),
        })
    return choices


@router.post("/generate", response_model=StoryResponse, status_code=status.HTTP_201_CREATED)
async def generate_story(
    body: StoryGenerateRequest,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm: LLMService = Depends(get_llm_service),
):
    """Generate a new personalized story."""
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
    topic = body.topic or "a fun adventure"

    # Look up pets
    pets_result = await db.execute(
        select(FamilyPet).where(FamilyPet.family_id == user["family_id"])
    )
    pets = pets_result.scalars().all()
    pet_line = f"- Pet sidekick: {pets[0].name} the {pets[0].type}" if pets else ""

    # Word count based on age
    word_counts = {
        "toddler": 200, "early_child": 350, "child": 500,
        "preteen": 750, "teen": 1000, "adult": 1200,
    }
    word_count = word_counts.get(level.level_key, 500)

    system_prompt = STORY_SYSTEM_PROMPT.format(
        vocab_grade=level.vocabulary_grade,
        max_words=level.max_sentence_length or 30,
    )
    user_prompt = STORY_USER_PROMPT.format(
        story_type=body.type,
        name=member.name,
        age=age,
        topic=topic,
        pet_line=pet_line,
        interests=", ".join(member.interests or ["learning new things"]),
        family_fact_line="",
        word_count=word_count,
    )

    story_text = await llm.generate(
        system_prompt=system_prompt,
        user_message=user_prompt,
        temperature=0.85,
        max_tokens=word_count * 3,
    )

    choice_points = _parse_choice_points(story_text)

    # Create session and story
    session = Session(member_id=member.id, mode="story")
    db.add(session)
    await db.flush()

    story_title = f"{member.name}'s {body.type.title()} Story: {topic.title()}"
    story = StorySession(
        session_id=session.id,
        member_id=member.id,
        title=story_title,
        topic=topic,
        full_text=story_text,
        personalization_context={
            "child_name": member.name,
            "pet": pets[0].name if pets else None,
            "interests": member.interests,
        },
        age_level=level.level_key,
        duration_seconds=0,
        completed=False,
    )
    db.add(story)
    await db.flush()

    return StoryResponse(
        story_id=story.id,
        title=story_title,
        text=story_text,
        choice_points=choice_points,
        age_level=level.level_key,
        topic=topic,
    )


@router.post("/{story_id}/choice")
async def make_story_choice(
    story_id: UUID,
    body: StoryChoiceRequest,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm: LLMService = Depends(get_llm_service),
):
    """Make a choice at a story choice point and continue the story."""
    result = await db.execute(
        select(StorySession).where(StorySession.id == story_id)
    )
    story = result.scalar_one_or_none()
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    # Generate continuation based on choice
    continuation = await llm.generate(
        system_prompt="Continue this story based on the reader's choice. Keep the same style and tone.",
        user_message=f"Story so far:\n{story.full_text}\n\nThe reader chose: {body.selected}\n\nContinue the story (2-3 paragraphs):",
        temperature=0.85,
    )

    story.full_text = story.full_text + "\n\n" + continuation
    return {"continuation": continuation, "choice_made": body.selected}


@router.post("/{story_id}/rate")
async def rate_story(
    story_id: UUID,
    body: StoryRateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Rate a story (1-5 stars)."""
    result = await db.execute(
        select(StorySession).where(StorySession.id == story_id)
    )
    story = result.scalar_one_or_none()
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    story.rating = body.rating
    story.completed = True
    return {"status": "rated", "rating": body.rating}
