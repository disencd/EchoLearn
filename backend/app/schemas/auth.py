"""Auth schemas."""

from __future__ import annotations

from datetime import date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    family_name: str
    parent_name: str
    email: EmailStr
    password: str = Field(..., min_length=8)
    date_of_birth: date


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SwitchProfileRequest(BaseModel):
    member_id: UUID
    pin: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
