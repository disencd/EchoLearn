"""Family CRUD API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_embedding_service
from app.core.auth import hash_password
from app.db import get_db
from app.models.family import Family, FamilyContext, FamilyMember, FamilyPet
from app.schemas.family import (
    FamilyContextCreate,
    FamilyContextResponse,
    FamilyMemberCreate,
    FamilyMemberResponse,
    FamilyMemberUpdate,
    FamilyPetCreate,
    FamilyPetResponse,
    FamilyResponse,
    FamilyUpdate,
)
from app.services.embedding import EmbeddingService

router = APIRouter(prefix="/family", tags=["family"])


@router.get("", response_model=FamilyResponse)
async def get_family(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get family details with all members and pets."""
    result = await db.execute(
        select(Family)
        .where(Family.id == user["family_id"])
        .options(
            selectinload(Family.members),
            selectinload(Family.pets),
        )
    )
    family = result.scalar_one_or_none()
    if not family:
        raise HTTPException(status_code=404, detail="Family not found")
    return family


@router.put("", response_model=FamilyResponse)
async def update_family(
    body: FamilyUpdate,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update family settings (parent only)."""
    if user["role"] != "parent":
        raise HTTPException(status_code=403, detail="Only parents can update family settings")

    result = await db.execute(
        select(Family)
        .where(Family.id == user["family_id"])
        .options(selectinload(Family.members), selectinload(Family.pets))
    )
    family = result.scalar_one_or_none()
    if not family:
        raise HTTPException(status_code=404, detail="Family not found")

    if body.name is not None:
        family.name = body.name
    if body.settings is not None:
        family.settings = body.settings

    return family


@router.post("/members", response_model=FamilyMemberResponse, status_code=status.HTTP_201_CREATED)
async def add_member(
    body: FamilyMemberCreate,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a new family member (parent only)."""
    if user["role"] != "parent":
        raise HTTPException(status_code=403, detail="Only parents can add members")

    member = FamilyMember(
        family_id=user["family_id"],
        name=body.name,
        role=body.role,
        date_of_birth=body.date_of_birth,
        interests=body.interests,
        email=body.email,
        hashed_password=hash_password(body.password) if body.password else None,
        is_active=True,
    )
    db.add(member)
    await db.flush()
    await db.refresh(member)
    return member


@router.put("/members/{member_id}", response_model=FamilyMemberResponse)
async def update_member(
    member_id: UUID,
    body: FamilyMemberUpdate,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a family member's profile."""
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(member, field, value)

    return member


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    member_id: UUID,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a family member (parent only, soft delete)."""
    if user["role"] != "parent":
        raise HTTPException(status_code=403, detail="Only parents can remove members")

    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.family_id == user["family_id"],
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member.is_active = False


# ── Pets ─────────────────────────────────────────────────────────────────────


@router.post("/pets", response_model=FamilyPetResponse, status_code=status.HTTP_201_CREATED)
async def add_pet(
    body: FamilyPetCreate,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a family pet."""
    pet = FamilyPet(
        family_id=user["family_id"],
        name=body.name,
        type=body.type,
    )
    db.add(pet)
    await db.flush()
    await db.refresh(pet)
    return pet


# ── Context Facts ────────────────────────────────────────────────────────────


@router.post("/context", response_model=FamilyContextResponse, status_code=status.HTTP_201_CREATED)
async def add_context(
    body: FamilyContextCreate,
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
):
    """Add a family context fact (used for RAG personalization)."""
    # Generate embedding for the fact
    try:
        embedding = await embedding_service.generate(body.fact)
    except Exception:
        embedding = None

    context = FamilyContext(
        family_id=user["family_id"],
        fact=body.fact,
        embedding=embedding,
        added_by=user["member_id"],
    )
    db.add(context)
    await db.flush()
    await db.refresh(context)
    return context


@router.get("/context", response_model=list[FamilyContextResponse])
async def list_context(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all family context facts."""
    result = await db.execute(
        select(FamilyContext).where(FamilyContext.family_id == user["family_id"])
    )
    return result.scalars().all()
