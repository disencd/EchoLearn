"""Permission checks for API access."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.family import FamilyMember


async def check_family_access(
    db: AsyncSession,
    member_id: UUID,
    family_id: UUID,
) -> bool:
    """Check if a member belongs to the specified family."""
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.family_id == family_id,
        )
    )
    return result.scalar_one_or_none() is not None


async def check_parent_role(
    db: AsyncSession,
    member_id: UUID,
) -> bool:
    """Check if a member has the parent role."""
    result = await db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id,
            FamilyMember.role == "parent",
        )
    )
    return result.scalar_one_or_none() is not None
