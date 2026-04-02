"""Story Engine -- Personalized, age-adapted story generation."""

from __future__ import annotations

import logging
import re
import uuid as _uuid
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.age_adapter import build_system_prompt, resolve_age_level
from app.models.content import StorySession
from app.models.family import FamilyMember, FamilyPet
from app.services.llm import LLMService

logger = logging.getLogger(__name__)

_CHOICE_RE = re.compile(r"\[CHOICE:\s*(.+?)\s*\|\s*(.+?)\s*\]", re.IGNORECASE)

_STORY_LENGTH: dict[str, str] = {
    "toddler": "150-250 words",
    "early_child": "250-400 words",
    "child": "400-700 words",
    "preteen": "700-1000 words",
    "teen": "1000-1500 words",
    "adult": "1500-2500 words",
}


def _compute_age(dob: date) -> int:
    return (date.today() - dob).days // 365


def _parse_choice_points(text: str) -> list[dict]:
    choices: list[dict] = []
    for match in _CHOICE_RE.finditer(text):
        choices.append({
            "id": str(_uuid.uuid4()),
            "option_a": match.group(1).strip(),
            "option_b": match.group(2).strip(),
            "position": match.start(),
        })
    return choices


class StoryEngine:
    def __init__(self, llm_service: LLMService) -> None:
        self._llm = llm_service

    async def generate_story(
        self,
        member_id: UUID,
        topic: str | None,
        story_type: str,
        db: AsyncSession,
    ) -> dict:
        stmt = select(FamilyMember).where(FamilyMember.id == member_id)
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()
        if member is None:
            raise ValueError(f"FamilyMember with id={member_id} not found")

        pet_stmt = select(FamilyPet).where(FamilyPet.family_id == member.family_id)
        pet_result = await db.execute(pet_stmt)
        pets = pet_result.scalars().all()

        age = _compute_age(member.date_of_birth)
        level = resolve_age_level(age)

        pet_info = ""
        pet_context: dict = {}
        if pets:
            first_pet = pets[0]
            pet_info = f"- Pet sidekick: {first_pet.name} the {first_pet.type}"
            pet_context = {"pet_name": first_pet.name, "pet_type": first_pet.type}

        interests = member.interests or []
        interests_str = ", ".join(interests) if interests else "general curiosity"
        story_length = _STORY_LENGTH.get(level.level_key, "400-700 words")
        topic_line = f"Topic to teach: {topic}" if topic else "Topic: a fun, educational adventure"

        story_prompt = (
            f"Write a {story_type} story for {member.name} (age {age}).\n\n"
            f"{topic_line}\n\n"
            f"Personalization:\n"
            f"- Main character name: {member.name}\n"
            f"{pet_info}\n"
            f"- Setting preference: based on interests ({interests_str})\n\n"
            f"Constraints:\n"
            f"- Length: {story_length}\n"
            f"- Vocabulary: grade {level.vocabulary_grade}\n"
            f"- Include 1-2 choice points marked as [CHOICE: option_a | option_b]\n"
            f"- Include 1 knowledge check marked as [CHECK: question]\n"
            f"- End with a gentle summary of what was learned\n"
            f"- Tone: warm, encouraging, wonder-filled\n\n"
            f"Start the story with a title on the first line prefixed with 'Title: '."
        )

        system_prompt = build_system_prompt(
            member_name=member.name,
            member_age=age,
            level=level,
            interests=interests,
        )

        raw_story = await self._llm.generate(
            system_prompt=system_prompt,
            user_message=story_prompt,
            temperature=0.85,
        )

        lines = raw_story.strip().split("\n", 1)
        title = "Untitled Story"
        story_text = raw_story
        if lines and lines[0].lower().startswith("title:"):
            title = lines[0].split(":", 1)[1].strip()
            story_text = lines[1].strip() if len(lines) > 1 else ""

        choice_points = _parse_choice_points(story_text)

        personalization_context = {
            "child_name": member.name,
            **pet_context,
            "interests": interests,
            "story_type": story_type,
        }

        return {
            "title": title,
            "text": story_text,
            "age_level": level.level_key,
            "topic": topic or story_type,
            "choice_points": choice_points,
            "personalization_context": personalization_context,
        }
