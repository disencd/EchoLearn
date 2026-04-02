"""Auth API routes: register, login, profile switching."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import create_access_token, hash_password, verify_password
from app.db import get_db
from app.models.family import Family, FamilyMember
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    SwitchProfileRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Create a new family account with the first parent member."""
    # Check if email already exists
    existing = await db.execute(
        select(FamilyMember).where(FamilyMember.email == body.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create family
    family = Family(name=body.family_name)
    db.add(family)
    await db.flush()

    # Create parent member
    member = FamilyMember(
        family_id=family.id,
        name=body.parent_name,
        role="parent",
        date_of_birth=body.date_of_birth,
        email=body.email,
        hashed_password=hash_password(body.password),
        is_active=True,
    )
    db.add(member)
    await db.flush()

    token = create_access_token(
        family_id=family.id, member_id=member.id, role="parent"
    )
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Log in as a parent member."""
    result = await db.execute(
        select(FamilyMember).where(FamilyMember.email == body.email)
    )
    member = result.scalar_one_or_none()

    if not member or not member.hashed_password:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(body.password, member.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(
        family_id=member.family_id, member_id=member.id, role=member.role
    )
    return TokenResponse(access_token=token)


@router.post("/switch-profile", response_model=TokenResponse)
async def switch_profile(
    body: SwitchProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """Switch to a different family member profile (PIN for children)."""
    result = await db.execute(
        select(FamilyMember).where(FamilyMember.id == body.member_id)
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if not member.is_active:
        raise HTTPException(status_code=400, detail="Profile is inactive")

    # If child has a PIN, verify it
    if member.role == "child" and member.pin_hash:
        if not body.pin:
            raise HTTPException(status_code=400, detail="PIN required")
        if not verify_password(body.pin, member.pin_hash):
            raise HTTPException(status_code=401, detail="Invalid PIN")

    token = create_access_token(
        family_id=member.family_id, member_id=member.id, role=member.role
    )
    return TokenResponse(access_token=token)
