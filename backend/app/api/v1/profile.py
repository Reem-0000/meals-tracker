"""Per-user nutrition profile, targets, custom habits, and saved foods endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_user_repo
from app.db.models import UserORM
from app.domain.profile import ProfileResponse, ProfileUpdate
from app.repositories.user_repo import UserRepository

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse)
async def get_profile(
    current_user: UserORM = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repo),
) -> ProfileResponse:
    return await user_repo.get_profile(current_user)


@router.put("", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdate,
    current_user: UserORM = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repo),
) -> ProfileResponse:
    return await user_repo.update_profile(current_user, payload)
