"""Authentication and user identity Pydantic models."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Payload to register a new user account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    invite_code: str | None = Field(default=None, max_length=64)


class LoginRequest(BaseModel):
    """Payload to authenticate an existing user."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserPublic(BaseModel):
    """Public representation of a user (never exposes password hashes)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    display_name: str
    created_at: datetime.datetime


class TokenResponse(BaseModel):
    """JWT bearer token response paired with the authenticated user."""

    access_token: str
    token_type: str = "bearer"
    user: UserPublic
