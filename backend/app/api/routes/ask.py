"""Ask (Explanation Engine) API routes."""

import time
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_embedding_service, get_llm_service
from app.core.security import check_input_safety, check_output_safety
from app.db import get_db
from app.engine.age_adapter import adjust_level, build_system_prompt, resolve_age_level
from app.engine.context_retriever import ContextRetriever
from app.models.family import FamilyMember
from app.models.session import Interaction, Session
from app.schemas.ask import AskAdjustRequest, AskRequest, AskResponse
from app.services.embedding import EmbeddingService
from app.services.llm import LLMService

router = APIRouter(prefix="/ask", tags=["ask"])


@router.post("", response_model=AskResponse)
async def ask_question(
    body: AskRequest,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm: LLMService = Depends(get_llm_service),
    embedding_svc: EmbeddingService = Depends(get_embedding_service),
):
    """Ask a question and get an age-adapted answer."""
    start = time.time()

    # Safety check on input
    is_safe, reason = check_input_safety(body.question)
    if not is_safe:
        raise HTTPException(status_code=400, detail=f"Input blocked: {reason}")

    # Look up the member
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == body.member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Compute age and resolve level
    from datetime import date

    age = (date.today() - member.date_of_birth).days // 365
    level = resolve_age_level(age)

    # Retrieve family context
    retriever = ContextRetriever(embedding_svc)
    context_facts = await retriever.get_relevant_context(
        family_id=member.family_id, query=body.question, db=db
    )
    recent = await retriever.get_recent_interactions(member_id=member.id, db=db)

    # Build prompt and generate
    system_prompt = build_system_prompt(
        member_name=member.name,
        member_age=age,
        level=level,
        family_context=context_facts,
        interests=member.interests or [],
        recent_interactions=recent,
    )
    answer = await llm.generate(system_prompt=system_prompt, user_message=body.question)

    # Safety filter on output
    _, answer = check_output_safety(answer, level.level_key)

    # Extract topics
    topic_tags = await llm.extract_topics(body.question)

    # Create or get session
    session = Session(member_id=member.id, mode="ask")
    db.add(session)
    await db.flush()

    # Log interaction
    latency_ms = int((time.time() - start) * 1000)
    interaction = Interaction(
        session_id=session.id,
        member_id=member.id,
        input_type="text",
        input_text=body.question,
        response_text=answer,
        age_level_used=level.level_key,
        topic_tags=topic_tags,
        llm_model=llm.model,
        latency_ms=latency_ms,
    )
    db.add(interaction)
    await db.flush()

    # Generate follow-up suggestions
    follow_ups = [
        f"Want to hear a story about {topic_tags[0]}?" if topic_tags else "Want to hear a story?",
        "Want a quiz on this topic?",
        "Tell me more!",
    ]

    return AskResponse(
        answer=answer,
        age_level=level.level_key,
        topic_tags=topic_tags,
        follow_up_suggestions=follow_ups,
        interaction_id=interaction.id,
    )


@router.post("/adjust", response_model=AskResponse)
async def adjust_answer(
    body: AskAdjustRequest,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm: LLMService = Depends(get_llm_service),
    embedding_svc: EmbeddingService = Depends(get_embedding_service),
):
    """Adjust the last answer's complexity level."""
    # Look up the original interaction
    result = await db.execute(
        select(Interaction).where(Interaction.id == body.interaction_id)
    )
    interaction = result.scalar_one_or_none()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    # Adjust level
    new_level = adjust_level(interaction.age_level_used, body.direction)

    # Look up member
    result = await db.execute(
        select(FamilyMember).where(FamilyMember.id == interaction.member_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    from datetime import date

    age = (date.today() - member.date_of_birth).days // 365

    # Rebuild prompt with new level
    retriever = ContextRetriever(embedding_svc)
    context_facts = await retriever.get_relevant_context(
        family_id=member.family_id, query=interaction.input_text, db=db
    )

    system_prompt = build_system_prompt(
        member_name=member.name,
        member_age=age,
        level=new_level,
        family_context=context_facts,
        interests=member.interests or [],
        recent_interactions=[],
    )

    direction_note = (
        "Please explain this more simply, as if to a younger child."
        if body.direction == "simpler"
        else "Please provide a more detailed, in-depth explanation."
    )
    user_message = f"{direction_note}\n\nOriginal question: {interaction.input_text}"
    answer = await llm.generate(system_prompt=system_prompt, user_message=user_message)

    _, answer = check_output_safety(answer, new_level.level_key)

    # Log new interaction
    new_interaction = Interaction(
        session_id=interaction.session_id,
        member_id=interaction.member_id,
        input_type="text",
        input_text=f"[{body.direction}] {interaction.input_text}",
        response_text=answer,
        age_level_used=new_level.level_key,
        topic_tags=interaction.topic_tags,
        llm_model=llm.model,
        latency_ms=0,
    )
    db.add(new_interaction)
    await db.flush()

    return AskResponse(
        answer=answer,
        age_level=new_level.level_key,
        topic_tags=interaction.topic_tags or [],
        follow_up_suggestions=["Tell me more!", "Want a quiz?"],
        interaction_id=new_interaction.id,
    )
