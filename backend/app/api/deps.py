"""API dependency injection."""

from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.auth import decode_access_token
from app.db import get_db
from app.services.embedding import EmbeddingService
from app.services.llm import LLMService
from app.services.storage import StorageService

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Decode JWT and return current user info."""
    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return {
        "member_id": UUID(payload["sub"]),
        "family_id": UUID(payload["family_id"]),
        "role": payload["role"],
    }


def get_llm_service() -> LLMService:
    return LLMService(api_key=settings.openai_api_key)


def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(api_key=settings.openai_api_key)


def get_storage_service() -> StorageService:
    return StorageService(
        endpoint_url=settings.s3_endpoint_url,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        bucket_name=settings.s3_bucket_name,
    )
