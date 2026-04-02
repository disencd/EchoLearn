"""Explanation Engine -- Age-adapted answer generation.

Orchestrates: member lookup -> age-level resolution -> context retrieval ->
prompt assembly -> LLM call -> topic extraction.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.age_adapter import adjust_level, build_system_prompt, resolve_age_level
from app.engine.context_retriever import ContextRetriever
from app.models.family import FamilyMember
from app.models.session import Interaction
from app.services.llm import LLMService

logger = logging.getLogger(__name__)

_TOPIC_TAG_RE = re.compile(r"\*\*(.+?)\*\*")


def _compute_age(dob: date) -> int:
    return (date.today() - dob).days // 365


def _extract_topic_tags(text: str) -> list[str]:
    tags = _TOPIC_TAG_RE.findall(text)
    seen: set[str] = set()
    unique: list[str] = []
    for tag in tags:
        normalised = tag.strip().lower()
        if normalised and normalised not in seen:
            seen.add(normalised)
            unique.append(tag.strip())
    return unique[:10]


def _suggest_follow_ups(question: str, age_level: str) -> list[str]:
    if age_level in ("toddler", "early_child"):
        return [
            "Want to hear a fun story about this?",
            "Should I explain it again?",
        ]
    suggestions = [
        "Want me to explain that in a different way?",
        "Should I tell you a story about this?",
        "Want to take a quiz on what you just learned?",
    ]
    if age_level in ("teen", "adult"):
        suggestions.append("Want to go deeper into the details?")
    return suggestions


class ExplainEngine:
    def __init__(self, llm_service: LLMService, context_retriever: ContextRetriever) -> None:
        self._llm = llm_service
        self._ctx = context_retriever

    async def explain(self, question: str, member_id: UUID, db: AsyncSession) -> dict:
        """Full explanation pipeline. Returns dict with answer, age_level, topic_tags, follow_up_suggestions."""
        stmt = select(FamilyMember).where(FamilyMember.id == member_id)
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()
        if member is None:
            raise ValueError(f"FamilyMember with id={member_id} not found")

        age = _compute_age(member.date_of_birth)
        level = resolve_age_level(age)

        family_context = await self._ctx.get_relevant_context(
            family_id=member.family_id, query=question, db=db
        )
        recent_interactions = await self._ctx.get_recent_interactions(
            member_id=member_id, db=db
        )

        system_prompt = build_system_prompt(
            member_name=member.name,
            member_age=age,
            level=level,
            family_context=family_context,
            interests=member.interests or [],
            recent_interactions=recent_interactions,
        )

        answer = await self._llm.generate(system_prompt=system_prompt, user_message=question)
        topic_tags = _extract_topic_tags(answer)
        follow_ups = _suggest_follow_ups(question, level.level_key)

        return {
            "answer": answer,
            "age_level": level.level_key,
            "topic_tags": topic_tags,
            "follow_up_suggestions": follow_ups,
        }

    async def adjust(self, interaction_id: UUID, direction: str, db: AsyncSession) -> dict:
        """Re-explain a previous interaction at a simpler or deeper level."""
        stmt = select(Interaction).where(Interaction.id == interaction_id)
        result = await db.execute(stmt)
        interaction = result.scalar_one_or_none()
        if interaction is None:
            raise ValueError(f"Interaction with id={interaction_id} not found")

        new_level = adjust_level(interaction.age_level_used, direction)

        stmt = select(FamilyMember).where(FamilyMember.id == interaction.member_id)
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()
        if member is None:
            raise ValueError(f"FamilyMember with id={interaction.member_id} not found")

        age = _compute_age(member.date_of_birth)
        family_context = await self._ctx.get_relevant_context(
            family_id=member.family_id, query=interaction.input_text, db=db
        )
        recent_interactions = await self._ctx.get_recent_interactions(
            member_id=member.id, db=db
        )

        system_prompt = build_system_prompt(
            member_name=member.name,
            member_age=age,
            level=new_level,
            family_context=family_context,
            interests=member.interests or [],
            recent_interactions=recent_interactions,
        )

        user_message = (
            f'I previously asked: "{interaction.input_text}"\n'
            f"Please re-explain your answer at a {direction} level."
        )
        answer = await self._llm.generate(system_prompt=system_prompt, user_message=user_message)
        topic_tags = _extract_topic_tags(answer)
        follow_ups = _suggest_follow_ups(interaction.input_text, new_level.level_key)

        return {
            "answer": answer,
            "age_level": new_level.level_key,
            "topic_tags": topic_tags,
            "follow_up_suggestions": follow_ups,
        }
