"""Context Retriever -- Family context RAG using pgvector.

Provides semantic search over FamilyContext facts and retrieval of
recent interaction summaries for a family member.
"""

from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.family import FamilyContext
from app.models.session import Interaction
from app.services.embedding import EmbeddingService

logger = logging.getLogger(__name__)


class ContextRetriever:
    def __init__(self, embedding_service: EmbeddingService) -> None:
        self._embedding = embedding_service

    async def get_relevant_context(
        self,
        family_id: UUID,
        query: str,
        db: AsyncSession,
        limit: int = 5,
    ) -> list[str]:
        """Return the top-k family-context facts most relevant to query via pgvector cosine similarity."""
        try:
            query_embedding = await self._embedding.generate(query)
            embedding_literal = f"[{','.join(str(v) for v in query_embedding)}]"

            stmt = (
                select(
                    FamilyContext.fact,
                    text(f"embedding <=> '{embedding_literal}'::vector AS distance"),
                )
                .where(FamilyContext.family_id == family_id)
                .order_by(text("distance"))
                .limit(limit)
            )
            result = await db.execute(stmt)
            return [row.fact for row in result.all()]

        except Exception:
            logger.exception("Failed to retrieve family context for family_id=%s", family_id)
            # Fallback: return all facts without ranking
            try:
                stmt = (
                    select(FamilyContext.fact)
                    .where(FamilyContext.family_id == family_id)
                    .limit(limit)
                )
                result = await db.execute(stmt)
                return [row.fact for row in result.all()]
            except Exception:
                return []

    async def get_recent_interactions(
        self,
        member_id: UUID,
        db: AsyncSession,
        limit: int = 10,
    ) -> list[str]:
        """Return short summaries of the member's most recent interactions."""
        try:
            stmt = (
                select(Interaction)
                .where(Interaction.member_id == member_id)
                .order_by(Interaction.timestamp.desc())
                .limit(limit)
            )
            result = await db.execute(stmt)
            interactions = result.scalars().all()

            summaries: list[str] = []
            for interaction in interactions:
                question = (interaction.input_text or "").strip()
                answer_preview = (interaction.response_text or "").strip()[:120]
                if question:
                    summaries.append(f"Q: {question} -> A: {answer_preview}")
            return summaries

        except Exception:
            logger.exception("Failed to retrieve recent interactions for member_id=%s", member_id)
            return []
