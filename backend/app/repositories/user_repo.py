"""Repository for user accounts and nutrition profiles."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import UserORM, UserProfileORM
from app.domain.profile import (
    CustomHabit,
    NutritionTargets,
    ProfileResponse,
    ProfileUpdate,
    SavedFood,
    default_habits,
)


class UserRepository:
    """Encapsulates all database queries for users and their profiles."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> UserORM | None:
        stmt = select(UserORM).where(UserORM.email == email.lower().strip())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: str) -> UserORM | None:
        return await self.session.get(UserORM, user_id)

    async def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        display_name: str,
    ) -> UserORM:
        user = UserORM(
            email=email.lower().strip(),
            password_hash=password_hash,
            display_name=display_name.strip(),
        )
        self.session.add(user)
        await self.session.flush()

        profile = UserProfileORM(
            user_id=user.id,
            targets_json=NutritionTargets().model_dump(),
            habits_json=[h.model_dump() for h in default_habits()],
            saved_foods_json=[],
        )
        self.session.add(profile)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def get_profile(self, user: UserORM) -> ProfileResponse:
        profile = await self.session.get(UserProfileORM, user.id)
        if profile is None:
            profile = UserProfileORM(
                user_id=user.id,
                targets_json=NutritionTargets().model_dump(),
                habits_json=[h.model_dump() for h in default_habits()],
                saved_foods_json=[],
            )
            self.session.add(profile)
            await self.session.commit()
            await self.session.refresh(profile)

        return ProfileResponse(
            display_name=user.display_name,
            dietary_preferences=profile.dietary_preferences,
            goal_summary=profile.goal_summary,
            enable_daily_dozen=profile.enable_daily_dozen,
            unit_system=profile.unit_system,
            targets=NutritionTargets.model_validate(profile.targets_json or {}),
            habits=[CustomHabit.model_validate(h) for h in (profile.habits_json or [])],
            saved_foods=[SavedFood.model_validate(f) for f in (profile.saved_foods_json or [])],
        )

    async def update_profile(self, user: UserORM, patch: ProfileUpdate) -> ProfileResponse:
        profile = await self.session.get(UserProfileORM, user.id)
        if profile is None:
            await self.get_profile(user)
            profile = await self.session.get(UserProfileORM, user.id)
            assert profile is not None

        if patch.display_name is not None:
            user.display_name = patch.display_name.strip()
        if patch.dietary_preferences is not None:
            profile.dietary_preferences = patch.dietary_preferences
        if patch.goal_summary is not None:
            profile.goal_summary = patch.goal_summary
        if patch.enable_daily_dozen is not None:
            profile.enable_daily_dozen = patch.enable_daily_dozen
        if patch.unit_system is not None:
            profile.unit_system = patch.unit_system
        if patch.targets is not None:
            profile.targets_json = patch.targets.model_dump()
        if patch.habits is not None:
            profile.habits_json = [h.model_dump() for h in patch.habits]
        if patch.saved_foods is not None:
            profile.saved_foods_json = [f.model_dump() for f in patch.saved_foods]

        await self.session.commit()
        await self.session.refresh(user)
        await self.session.refresh(profile)
        return await self.get_profile(user)
