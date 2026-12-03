"""Authentication endpoints: register, login, and current user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.deps import get_app_settings, get_auth_service, get_current_user
from app.core.config import Settings
from app.db.models import UserORM
from app.domain.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/config")
async def auth_config(settings: Settings = Depends(get_app_settings)) -> dict[str, object]:
    """Public metadata for the auth screen (invite-code requirement & AI provider)."""
    return {
        "invite_required": bool(settings.invite_code.strip()),
        "ai_provider": settings.ai_provider,
    }


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await auth_service.register(payload)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await auth_service.login(payload)


@router.get("/me", response_model=UserPublic)
async def me(current_user: UserORM = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(current_user)
