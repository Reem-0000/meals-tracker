"""Authentication endpoints: register, login, and current user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import get_app_settings, get_auth_service, get_current_user
from app.core.config import Settings
from app.core.rate_limit import client_ip_from_request
from app.db.models import UserORM
from app.domain.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _enforce_auth_rate_limit(request: Request) -> None:
    limiter = getattr(request.app.state, "auth_rate_limiter", None)
    settings = getattr(request.app.state, "settings", None)
    trust_proxy = bool(getattr(settings, "trust_proxy_headers", False))
    if limiter is not None:
        limiter.check(client_ip_from_request(request, trust_proxy_headers=trust_proxy))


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
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    _enforce_auth_rate_limit(request)
    return await auth_service.register(payload)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    _enforce_auth_rate_limit(request)
    return await auth_service.login(payload)


@router.get("/me", response_model=UserPublic)
async def me(current_user: UserORM = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(current_user)
