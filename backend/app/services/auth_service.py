"""Authentication and registration business logic."""

from __future__ import annotations

import hmac

from fastapi import HTTPException, status

from app.core.config import Settings
from app.core.security import create_access_token, hash_password, verify_password
from app.domain.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.repositories.user_repo import UserRepository


class AuthService:
    """Handles user registration (with optional invite code) and JWT login."""

    def __init__(self, user_repo: UserRepository, settings: Settings) -> None:
        self.user_repo = user_repo
        self.settings = settings

    async def register(self, payload: RegisterRequest) -> TokenResponse:
        required_invite = self.settings.invite_code.strip()
        if required_invite:
            provided = (payload.invite_code or "").strip()
            if not hmac.compare_digest(provided, required_invite):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Invalid or missing invite code.",
                )

        existing = await self.user_repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user = await self.user_repo.create_user(
            email=payload.email,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
        )
        token = create_access_token(user.id, self.settings)
        return TokenResponse(access_token=token, user=UserPublic.model_validate(user))

    async def login(self, payload: LoginRequest) -> TokenResponse:
        user = await self.user_repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        token = create_access_token(user.id, self.settings)
        return TokenResponse(access_token=token, user=UserPublic.model_validate(user))
